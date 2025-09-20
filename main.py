from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3

app = FastAPI(title="Locadora de Veículos (com Banco de Dados)")

# -----------------------------
# Conexão com banco SQLite
# -----------------------------
def get_db():
    conn = sqlite3.connect("locadora.db")
    conn.row_factory = sqlite3.Row
    return conn

# Criar tabelas (se não existirem)
with get_db() as conn:
    conn.execute("""
    CREATE TABLE IF NOT EXISTS veiculos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        marca TEXT,
        modelo TEXT,
        ano INTEGER,
        preco_dia REAL,
        disponivel INTEGER
    )
    """)
    conn.commit()

# -----------------------------
# Modelos Pydantic
# -----------------------------
class Veiculo(BaseModel):
    marca: str
    modelo: str
    ano: int
    preco_dia: float

class Aluguel(BaseModel):
    cliente: str
    dias: int

# -----------------------------
# Rotas
# -----------------------------
@app.get("/")
def home():
    return {"mensagem": "Bem-vindo à Locadora de Veículos com SQLite!"}

@app.post("/veiculos")
def adicionar_veiculo(v: Veiculo):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO veiculos (marca, modelo, ano, preco_dia, disponivel) VALUES (?, ?, ?, ?, ?)",
            (v.marca, v.modelo, v.ano, v.preco_dia, 1)
        )
        conn.commit()
    return {"mensagem": "Veículo adicionado com sucesso!"}

@app.get("/veiculos")
def listar_veiculos():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM veiculos").fetchall()
        return [dict(r) for r in rows]

@app.get("/veiculos/{veiculo_id}")
def detalhes_veiculo(veiculo_id: int):
    with get_db() as conn:
        v = conn.execute("SELECT * FROM veiculos WHERE id = ?", (veiculo_id,)).fetchone()
        if not v:
            raise HTTPException(status_code=404, detail="Veículo não encontrado")
        return dict(v)

@app.post("/veiculos/{veiculo_id}/alugar")
def alugar_veiculo(veiculo_id: int, dados: Aluguel):
    with get_db() as conn:
        v = conn.execute("SELECT * FROM veiculos WHERE id = ?", (veiculo_id,)).fetchone()
        if not v:
            raise HTTPException(status_code=404, detail="Veículo não encontrado")
        if v["disponivel"] == 0:
            raise HTTPException(status_code=400, detail="Veículo já alugado")

        valor_total = v["preco_dia"] * dados.dias
        conn.execute("UPDATE veiculos SET disponivel = 0 WHERE id = ?", (veiculo_id,))
        conn.commit()
        return {
            "mensagem": f"Veículo {v['marca']} {v['modelo']} alugado com sucesso!",
            "cliente": dados.cliente,
            "dias": dados.dias,
            "valor_total": valor_total
        }

@app.post("/veiculos/{veiculo_id}/devolver")
def devolver_veiculo(veiculo_id: int):
    with get_db() as conn:
        v = conn.execute("SELECT * FROM veiculos WHERE id = ?", (veiculo_id,)).fetchone()
        if not v:
            raise HTTPException(status_code=404, detail="Veículo não encontrado")
        if v["disponivel"] == 1:
            raise HTTPException(status_code=400, detail="Este veículo já está disponível")

        conn.execute("UPDATE veiculos SET disponivel = 1 WHERE id = ?", (veiculo_id,))
        conn.commit()
        return {"mensagem": f"Veículo {v['marca']} {v['modelo']} devolvido com sucesso!"}
