"""
SQLite 数据库连接与表定义。
使用 aiosqlite 实现异步数据库访问，管理 stocks 和 daily_ohlcv 两张表。
满足需求: 2.2（数据存储）、2.3（增量更新支持）、2.5（OHLCV 字段存储）
"""

from typing import List, Optional

import aiosqlite

from backend.config import DATABASE_PATH
from backend.models.schemas import DailyOHLCV, StockInfo


class Database:
    """SQLite 数据库管理类，负责表创建和 CRUD 操作。"""

    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path

    async def init_db(self) -> None:
        """创建 stocks 和 daily_ohlcv 表（如不存在）。"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS stocks (
                    code TEXT PRIMARY KEY,
                    name TEXT NOT NULL
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS daily_ohlcv (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stock_code TEXT NOT NULL,
                    date TEXT NOT NULL,
                    open REAL NOT NULL,
                    close REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    volume REAL NOT NULL,
                    UNIQUE(stock_code, date),
                    FOREIGN KEY (stock_code) REFERENCES stocks(code)
                )
                """
            )
            await db.commit()

    async def insert_stock(self, stock: StockInfo) -> None:
        """插入或更新一条股票信息。"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT OR REPLACE INTO stocks (code, name) VALUES (?, ?)",
                (stock.code, stock.name),
            )
            await db.commit()

    async def get_stocks(self) -> List[StockInfo]:
        """查询所有股票信息。"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT code, name FROM stocks") as cursor:
                rows = await cursor.fetchall()
                return [StockInfo(code=row["code"], name=row["name"]) for row in rows]

    async def insert_daily_ohlcv(
        self, stock_code: str, records: List[DailyOHLCV]
    ) -> None:
        """
        批量插入日K线数据。
        使用 INSERT OR IGNORE 配合 UNIQUE(stock_code, date) 约束，自动跳过重复记录。
        """
        if not records:
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.executemany(
                """
                INSERT OR IGNORE INTO daily_ohlcv
                    (stock_code, date, open, close, high, low, volume)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        stock_code,
                        r.date,
                        r.open,
                        r.close,
                        r.high,
                        r.low,
                        r.volume,
                    )
                    for r in records
                ],
            )
            await db.commit()

    async def get_daily_ohlcv(
        self,
        stock_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[DailyOHLCV]:
        """
        查询指定股票的日K线数据，可按日期范围过滤。
        返回结果按日期升序排列。
        """
        query = "SELECT date, open, close, high, low, volume FROM daily_ohlcv WHERE stock_code = ?"
        params: list = [stock_code]

        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)

        query += " ORDER BY date ASC"

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [
                    DailyOHLCV(
                        date=row["date"],
                        open=row["open"],
                        close=row["close"],
                        high=row["high"],
                        low=row["low"],
                        volume=row["volume"],
                    )
                    for row in rows
                ]

    async def get_last_date(self, stock_code: str) -> Optional[str]:
        """
        查询指定股票在本地数据库中的最后存储日期。
        用于增量更新判断。返回 None 表示本地无该股票数据。
        """
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT MAX(date) FROM daily_ohlcv WHERE stock_code = ?",
                (stock_code,),
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row and row[0] else None
