from __future__ import annotations

import asyncio
import hashlib
from pathlib import Path

import pandas as pd

from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models.entities import Dataset, DatasetFile, DatasetSource

settings = get_settings()
DATA_DIR = settings.base_dir / "data" / "seed"


async def seed() -> None:
    csv_path = DATA_DIR / "marketing_campaign.csv"
    df = pd.read_csv(csv_path)

    async with SessionLocal() as session:
        existing = await session.execute(select(Dataset).where(Dataset.name == "Marketing Campaign Performance"))
        if existing.scalars().first():
            print("Dataset already seeded")
            return

        dataset = Dataset(
            name="Marketing Campaign Performance",
            description="Seed dataset for deterministic analytics flows",
            schema={"columns": [{"name": col, "dtype": str(df[col].dtype)} for col in df.columns]},
            row_count=len(df),
            source=DatasetSource.INTERNAL,
        )
        session.add(dataset)
        await session.flush()

        dataset_file = DatasetFile(
            dataset_id=dataset.id,
            path=str(csv_path.relative_to(settings.base_dir)),
            checksum=hashlib.sha256(csv_path.read_bytes()).hexdigest(),
            file_type="csv",
        )
        session.add(dataset_file)
        await session.commit()
        print("Seeded dataset", dataset.id)


if __name__ == "__main__":
    asyncio.run(seed())

