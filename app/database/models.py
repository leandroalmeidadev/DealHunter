from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.connection import Base


class Oferta(Base):
    __tablename__ = "ofertas"

    __table_args__ = (
        UniqueConstraint(
            "marketplace",
            "id_produto",
            name="uq_marketplace_produto"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    marketplace = Column(String(30), nullable=False, default="shopee", index=True)
    id_produto = Column(String, nullable=False, index=True)

    nome = Column(String(255), nullable=False)
    preco_atual = Column(Float)
    preco_original = Column(Float)
    desconto = Column(Float)
    link = Column(Text)
    imagem = Column(Text)

    ativa = Column(Boolean, default=True)
    data_criacao = Column(DateTime, default=datetime.utcnow)
    ultima_verificacao = Column(DateTime)
    ultima_publicacao = Column(DateTime)
    quantidade_publicacoes = Column(Integer, default=0)

    publicacoes = relationship(
        "Publicacao",
        back_populates="oferta",
        cascade="all, delete-orphan"
    )


class Publicacao(Base):
    __tablename__ = "publicacoes"

    id = Column(Integer, primary_key=True, index=True)
    oferta_id = Column(Integer, ForeignKey("ofertas.id"), nullable=False)

    mensagem = Column(Text, nullable=False)
    status = Column(String(20), default="pendente")
    data_criacao = Column(DateTime, default=datetime.utcnow)
    data_publicacao = Column(DateTime)
    preco_publicado = Column(Float)
    data_tentativa = Column(DateTime)

    oferta = relationship("Oferta", back_populates="publicacoes")