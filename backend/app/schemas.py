from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Provider = Literal["mock", "openai", "gemini", "ollama", "compatible"]
Mode = Literal["A", "B", "C"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class Model(Input):
    provider: Provider = "mock"
    model: str = Field(
        default="demo-v1", min_length=1, max_length=150, pattern=r"^[A-Za-z0-9_.:/@-]+$"
    )


class GenerationSettings(Input):
    temperature: float = Field(default=0.2, ge=0, le=2)
    strategy: Literal["structured", "zero-shot"] = "structured"
    max_tokens: int = Field(default=2048, ge=64, le=16384)
    request_timeout: int = Field(default=60, ge=1, le=180)
    retries: int = Field(default=2, ge=0, le=4)
    custom_prompt: str = Field(default="", max_length=4000)


class Generate(Model, GenerationSettings):
    task_id: str
    seed: int = Field(default=42, ge=0, le=2147483647)


class Execute(Input):
    task_id: str
    code: str = Field(max_length=32000)
    shots: int = Field(default=1024, ge=64, le=8192)
    seed: int = Field(default=42, ge=0, le=2147483647)
    noise: bool = False


class Repair(Generate, Execute):
    mode: Mode = "C"
    max_repairs: int = Field(default=3, ge=0, le=8)


class Batch(GenerationSettings):
    task_ids: list[str] = Field(min_length=1, max_length=30)
    models: list[Model] = Field(
        default_factory=lambda: [Model()], min_length=1, max_length=12
    )
    runs: int = Field(default=3, ge=1, le=100)
    modes: list[Mode] = Field(
        default_factory=lambda: ["A", "B", "C"], min_length=1, max_length=3
    )
    max_repairs: int = Field(default=3, ge=0, le=8)
    shots: int = Field(default=1024, ge=64, le=8192)
    seed: int = Field(default=42, ge=0, le=2147483647)
    noise: bool = False


class Generation(BaseModel):
    raw: str
    code: str
    latency: float
    tokens: dict
    cost: float | None
    validation: dict
    prompt: str
    demo: bool


class ExecutionResult(BaseModel):
    model_config = ConfigDict(extra="allow")
    passed: bool
    syntax_valid: bool
    import_valid: bool
    signature_valid: bool
    api_compatible: bool
    executed: bool
    execution_time: float
    category: str | None
    error: str | None
    tests: list[dict]
    simulation: dict


class BenchmarkProgress(BaseModel):
    id: str
    status: str
    created: str
    settings: dict
    completed: int
    total: int
    error: str | None


class BenchmarkDetail(BenchmarkProgress):
    rows: list[dict]


class RepairResult(BaseModel):
    attempts: list[dict]
    held_out: ExecutionResult
    error: str | None
