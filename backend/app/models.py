from sqlalchemy import create_engine, Column, Integer, Float, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
import datetime

Base = declarative_base()

class SimulationRun(Base):
    __tablename__ = 'simulation_runs'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    policy_name = Column(String(100), nullable=False)
    policy_params = Column(Text, nullable=False)  # JSON-encoded policy sliders
    status = Column(String(50), default="running")  # running, completed, paused
    policy_analysis = Column(Text, nullable=True)  # JSON-encoded policy analyzer output
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    agent_states = relationship("AgentState", back_populates="run", cascade="all, delete-orphan")
    memories = relationship("MemoryEntry", back_populates="run", cascade="all, delete-orphan")
    interactions = relationship("AgentInteraction", back_populates="run", cascade="all, delete-orphan")
    metrics = relationship("SocietalMetrics", back_populates="run", cascade="all, delete-orphan")
    profiles = relationship("AgentProfile", back_populates="run", cascade="all, delete-orphan")
    edges = relationship("NetworkEdge", back_populates="run", cascade="all, delete-orphan")
    crises = relationship("CrisisEvent", back_populates="run", cascade="all, delete-orphan")

class AgentProfile(Base):
    __tablename__ = 'agent_profiles'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    agent_id = Column(String(50), nullable=False)
    name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(20), nullable=False)
    location = Column(String(100), nullable=False)
    occupation = Column(String(100), nullable=False)
    income = Column(Float, nullable=False)
    expenses = Column(Float, nullable=False)
    savings = Column(Float, nullable=False)
    family_id = Column(Integer, nullable=False)
    union_id = Column(String(50), nullable=True)
    political_group = Column(String(50), nullable=False)
    education = Column(String(100), nullable=False)
    goals = Column(Text, nullable=False)
    personality = Column(Text, nullable=False)
    is_representative = Column(Integer, default=0) # 1 if representative agent, 0 otherwise
    values = Column(Text, nullable=True) # JSON weights of core values
    state = Column(String(50), nullable=True)
    religion = Column(String(50), nullable=True)
    
    run = relationship("SimulationRun", back_populates="profiles")

class NetworkEdge(Base):
    __tablename__ = 'network_edges'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    source_agent_id = Column(String(50), nullable=False)
    target_agent_id = Column(String(50), nullable=False)
    edge_type = Column(String(30), nullable=False)  # family, friend, coworker, union
    
    run = relationship("SimulationRun", back_populates="edges")

class AgentState(Base):
    __tablename__ = 'agent_states'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    step = Column(Integer, nullable=False)
    agent_id = Column(String(50), nullable=False)
    name = Column(String(100), nullable=False)
    occupation = Column(String(100), nullable=False)
    
    cash = Column(Float, nullable=False)
    income = Column(Float, nullable=False)
    expenses = Column(Float, nullable=False)
    stress = Column(Float, nullable=False)        # 0 to 100
    sentiment = Column(Float, nullable=False)     # 0 to 100
    approval = Column(Float, nullable=False)      # 0 to 100
    opinion = Column(Text, nullable=True)         # Detailed text for representative agents
    action = Column(Text, nullable=True)          # Detailed text for representative agents
    direct_impact = Column(String(50), nullable=True) # High, Medium, Low, None
    affected_domains = Column(String(250), nullable=True) # JSON array of domains e.g. ["Education", "Transportation"]
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    run = relationship("SimulationRun", back_populates="agent_states")

class MemoryEntry(Base):
    __tablename__ = 'memory_entries'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    agent_id = Column(String(50), nullable=False)
    step = Column(Integer, nullable=False)
    description = Column(Text, nullable=False)
    importance = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    run = relationship("SimulationRun", back_populates="memories")

class AgentInteraction(Base):
    __tablename__ = 'agent_interactions'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    step = Column(Integer, nullable=False)
    agent_id_1 = Column(String(50), nullable=False)
    agent_id_2 = Column(String(50), nullable=False)
    agent_name_1 = Column(String(100), nullable=False)
    agent_name_2 = Column(String(100), nullable=False)
    dialogue = Column(Text, nullable=False)
    sentiment_shift_1 = Column(Float, default=0.0)
    sentiment_shift_2 = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    run = relationship("SimulationRun", back_populates="interactions")

class SocietalMetrics(Base):
    __tablename__ = 'societal_metrics'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    step = Column(Integer, nullable=False)
    
    approval_rate = Column(Float, nullable=False)
    compliance_rate = Column(Float, nullable=False)
    satisfaction_index = Column(Float, nullable=False)
    economic_stress = Column(Float, nullable=False)
    protest_likelihood = Column(Float, nullable=False)
    social_trust = Column(Float, nullable=False)
    unrest_index = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    run = relationship("SimulationRun", back_populates="metrics")

class CrisisEvent(Base):
    __tablename__ = 'crisis_events'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(Integer, ForeignKey('simulation_runs.id', ondelete="CASCADE"), nullable=False)
    step = Column(Integer, nullable=False)
    crisis_type = Column(String(50), nullable=False)  # terrorist_attack, exam_leak, natural_disaster, custom
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    run = relationship("SimulationRun", back_populates="crises")

# Database initialization helper
import os
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
KRATOS_DB_PATH = os.path.join(BASE_DIR, "kratos.db")
SOCIOSIM_DB_PATH = os.path.join(BASE_DIR, "sociosim.db")
DEFAULT_DB_PATH = KRATOS_DB_PATH if os.path.exists(KRATOS_DB_PATH) else (SOCIOSIM_DB_PATH if os.path.exists(SOCIOSIM_DB_PATH) else KRATOS_DB_PATH)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)
