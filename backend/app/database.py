from datetime import datetime, timezone
import os
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    create_engine,
    event,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import ROOT

(ROOT / "results").mkdir(exist_ok=True)
engine = create_engine(
    os.getenv(
        "DATABASE_URL", "sqlite:///" + (ROOT / "results" / "bench.db").as_posix()
    ),
    connect_args={"check_same_thread": False, "timeout": 30},
)


@event.listens_for(engine, "connect")
def configure(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA journal_mode=WAL")


Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Task(Base):
    __tablename__ = "benchmark_tasks"
    id = Column(String, primary_key=True)
    data = Column(JSON, nullable=False)


class ModelConfig(Base):
    __tablename__ = "llm_configurations"
    id = Column(String, primary_key=True)
    data = Column(JSON, nullable=False)


class Run(Base):
    __tablename__ = "benchmark_runs"
    id = Column(String, primary_key=True)
    status = Column(String, nullable=False)
    created = Column(String, default=now)
    settings = Column(JSON, nullable=False)
    completed = Column(Integer, default=0)
    total = Column(Integer, nullable=False)
    error = Column(String)


class GenerationRecord(Base):
    __tablename__ = "generation_attempts"
    id = Column(Integer, primary_key=True)
    run_id = Column(ForeignKey("benchmark_runs.id"), index=True)
    task_id = Column(ForeignKey("benchmark_tasks.id"))
    config_id = Column(ForeignKey("llm_configurations.id"))
    sample = Column(Integer)
    data = Column(JSON)
    error = Column(String)


class Outcome(Base):
    __tablename__ = "execution_results"
    id = Column(Integer, primary_key=True)
    generation_id = Column(ForeignKey("generation_attempts.id"), index=True)
    mode = Column(String)
    data = Column(JSON)


class RepairRecord(Base):
    __tablename__ = "repair_attempts"
    id = Column(Integer, primary_key=True)
    outcome_id = Column(ForeignKey("execution_results.id"), index=True)
    attempt = Column(Integer)
    data = Column(JSON)


class TestRecord(Base):
    __tablename__ = "test_results"
    id = Column(Integer, primary_key=True)
    outcome_id = Column(ForeignKey("execution_results.id"))
    stage = Column(String)
    data = Column(JSON)


class Failure(Base):
    __tablename__ = "failure_records"
    id = Column(Integer, primary_key=True)
    outcome_id = Column(ForeignKey("execution_results.id"), index=True)
    data = Column(JSON)


class Aggregate(Base):
    __tablename__ = "aggregated_metrics"
    run_id = Column(ForeignKey("benchmark_runs.id"), primary_key=True)
    data = Column(JSON)


class Activity(Base):
    __tablename__ = "playground_activity"
    id = Column(Integer, primary_key=True)
    created = Column(String, default=now)
    kind = Column(String, nullable=False)
    settings = Column(JSON, nullable=False)
    result = Column(JSON, nullable=False)
