from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.engines.ranking.score import DEFAULT


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True
    )


class ProjectIn(Input):
    name: str = Field(min_length=1, max_length=100)


class Manual(Input):
    protein_id: int
    residues: list[str] = Field(min_length=1, max_length=500)


class Predict(Input):
    protein_id: int
    chain: str | None = None


class Generation(Input):
    execution: Literal["configured", "local"] = "configured"
    pocket_id: int
    seed: int = Field(default=42, ge=1, le=2147483647)
    count: int = Field(default=1, ge=1, le=32)


class Control(Input):
    pocket_id: int
    seed: int = Field(default=42, ge=1, le=2147483647)
    smiles: str = Field(min_length=1, max_length=500)
    name: str = Field(min_length=1, max_length=100)


class Docking(Input):
    molecule_id: int
    seed: int = Field(default=42, ge=1, le=2147483647)
    box_size: float = Field(default=20, ge=8, le=40)
    exhaustiveness: int = Field(default=4, ge=1, le=32)


class Rank(Input):
    project_id: int
    weights: dict[str, float] = Field(default_factory=lambda: DEFAULT.copy())

    @field_validator("weights")
    @classmethod
    def check(cls, weights):
        import math

        if (
            set(weights) != set(DEFAULT)
            or min(weights.values()) < 0
            or not math.isclose(sum(weights.values()), 1, abs_tol=1e-6)
        ):
            raise ValueError("Weights must sum to one")
        return weights


class Policy(ProjectIn):
    project_id: int
    pocket_ids: list[int] = Field(min_length=1)
    held_out_ids: list[int] = Field(min_length=1)
    iterations: int = Field(default=250, ge=1, le=10000)
    batch_size: int = Field(default=128, ge=2, le=1024)
    epochs: int = Field(default=4, ge=1, le=20)
    epsilon: float = Field(default=0.2, gt=0, lt=1)
    beta: float = Field(default=0.01, ge=0)
    lr: float = Field(default=1e-5, gt=0, lt=1)
    seed: int = Field(default=42, ge=1, le=2147483647)


class Train(Input):
    experiment_id: int


class Diagnostic(Input):
    project_id: int
    seed: int = Field(default=42, ge=1, le=2147483646)
