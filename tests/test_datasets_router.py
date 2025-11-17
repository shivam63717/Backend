import datetime
import uuid

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.api import deps
from app.core.pagination import Pagination
from app.main import app
from app.models.entities import Dataset, DatasetSource


class FakeDatasetRepo:
    def __init__(self) -> None:
        self.dataset = Dataset(
            name="Test Dataset",
            description="",
            schema={"columns": []},
            row_count=10,
            source=DatasetSource.INTERNAL,
        )
        self.dataset.id = uuid.uuid4()
        now = datetime.datetime.utcnow()
        self.dataset.created_at = now
        self.dataset.updated_at = now
        self.dataset.files = []

    async def paginate(self, **kwargs):
        return [self.dataset], Pagination(page=1, page_size=25, total=1)

    async def get_with_files(self, dataset_id):
        return self.dataset

    async def load_dataframe(self, dataset, columns=None):
        return pd.DataFrame({"spend": [1, 2, 3], "revenue": [3, 4, 5]})


@pytest.fixture
def client():
    app.dependency_overrides[deps.get_dataset_repo] = lambda: FakeDatasetRepo()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_list_datasets(client: TestClient):
    response = client.get("/api/v1/datasets")
    assert response.status_code == 200
    assert response.json()["data"][0]["name"] == "Test Dataset"

