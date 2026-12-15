"""Shared base for Pydantic v2 schemas that use field names under the `model_` prefix."""
from pydantic import BaseModel, ConfigDict


class SchemaWithModelFields(BaseModel):
    """Avoid UserWarning: conflict with protected namespace \"model_\"."""

    model_config = ConfigDict(protected_namespaces=())
