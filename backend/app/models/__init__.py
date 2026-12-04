from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, Text, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app.settings import DATA, DATABASE_URL


class Base(DeclarativeBase):
    pass


class Record(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(primary_key=True)
    created: Mapped[str] = mapped_column(
        default=lambda: datetime.now(timezone.utc).isoformat()
    )

    def public(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class User(Record):
    __tablename__ = "users"
    name: Mapped[str]


class Project(Record):
    __tablename__ = "projects"
    name: Mapped[str]
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))


class Protein(Record):
    __tablename__ = "proteins"
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    name: Mapped[str]
    sha256: Mapped[str]
    format: Mapped[str]
    summary: Mapped[dict] = mapped_column(JSON)


class Pocket(Record):
    __tablename__ = "pockets"
    protein_id: Mapped[int] = mapped_column(ForeignKey("proteins.id"))
    method: Mapped[str]
    residues: Mapped[list] = mapped_column(JSON)
    center: Mapped[list] = mapped_column(JSON)
    details: Mapped[dict] = mapped_column(JSON)


class Job(Record):
    __tablename__ = "jobs"
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    kind: Mapped[str]
    status: Mapped[str] = mapped_column(default="queued", index=True)
    config: Mapped[dict] = mapped_column(JSON)
    log: Mapped[str] = mapped_column(Text, default="")
    result: Mapped[dict] = mapped_column(JSON, default=dict)


class Molecule(Record):
    __tablename__ = "molecules"
    pocket_id: Mapped[int] = mapped_column(ForeignKey("pockets.id"))
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    name: Mapped[str]
    smiles: Mapped[str]
    sdf: Mapped[str] = mapped_column(Text)
    provenance: Mapped[dict] = mapped_column(JSON)

    def summary(self):
        return {k: v for k, v in self.public().items() if k != "sdf"}


class Properties(Record):
    __tablename__ = "molecular_properties"
    molecule_id: Mapped[int] = mapped_column(ForeignKey("molecules.id"), unique=True)
    values: Mapped[dict] = mapped_column(JSON)


class Dock(Record):
    __tablename__ = "docking_results"
    molecule_id: Mapped[int] = mapped_column(ForeignKey("molecules.id"))
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    score: Mapped[float]
    pose: Mapped[str] = mapped_column(Text)
    validation: Mapped[dict] = mapped_column(JSON)


class Ranking(Record):
    __tablename__ = "ranking_results"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    molecule_id: Mapped[int] = mapped_column(ForeignKey("molecules.id"))
    dock_id: Mapped[int | None] = mapped_column(ForeignKey("docking_results.id"))
    score: Mapped[float | None]
    components: Mapped[dict] = mapped_column(JSON)


class Experiment(Record):
    __tablename__ = "policy_experiments"
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    name: Mapped[str]
    config: Mapped[dict] = mapped_column(JSON)
    status: Mapped[str]


class Trajectory(Record):
    __tablename__ = "diffusion_trajectories"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    t: Mapped[int]
    data: Mapped[dict] = mapped_column(JSON)


class RewardEvaluation(Record):
    __tablename__ = "reward_evaluations"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    values: Mapped[dict] = mapped_column(JSON)


class Checkpoint(Record):
    __tablename__ = "training_checkpoints"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    sha256: Mapped[str]
    data: Mapped[bytes]


class Metric(Record):
    __tablename__ = "evaluation_metrics"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"))
    epoch: Mapped[int]
    values: Mapped[dict] = mapped_column(JSON)


DATA.mkdir(parents=True, exist_ok=True)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30}
    if DATABASE_URL.startswith("sqlite")
    else {},
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def sqlite_options(db, _):
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA journal_mode=WAL")


Session = sessionmaker(engine, expire_on_commit=False)
