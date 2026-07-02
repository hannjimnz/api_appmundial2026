from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import psycopg2
import os
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi import Depends, status
#from fastapi.security import OAuth2PasswordRequestForm



# Cargar variables de entorno
load_dotenv()

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="login"
)
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
)

app = FastAPI(
    title="API Mundial 2026",
    description="API para Flutter",
    version="1.0"
)

# CONFIGURACIÓN CORS

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cambiar por la URL de Flutter en producción
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MODELOS

class UsuarioRegistro(BaseModel):
    nombre: str = Field(
        min_length=3,
        max_length=50
    )
    password: str = Field(
        min_length=6,
        max_length=100
    )


class UsuarioLogin(BaseModel):
    nombre: str
    password: str

# class Usuario(BaseModel):
#     nombre: str = Field(
#         min_length=3,
#         max_length=50,
#         description="Nombre del usuario"
#     )

# CONEXIÓN A POSTGRESQL

def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(password: str, hashed_password: str):
    return pwd_context.verify(password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


async def get_current_user(token: str = Depends(oauth2_scheme)
                           
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        username = payload.get("sub")

        if username is None:
            raise credentials_exception

        return username

    except JWTError:
        raise credentials_exception




def conectar():
    print("Usuario:", os.getenv("DB_USER"))
    print("Base:", os.getenv("DB_NAME"))



    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        database=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        port=os.getenv("DB_PORT")
    )

# USUARIOS

@app.get("/usuarios")
def obtener_usuarios(usuario: str = Depends(get_current_user)):

    conn = None
    cursor = None

    try:
        conn = conectar()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id_usuario, nombre
            FROM usuarios;
        """)

        filas = cursor.fetchall()

        resultado = [
            {
                "id_usuario": fila[0],
                "nombre": fila[1]
            }
            for fila in filas
        ]

        return resultado

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener usuarios: {str(e)}"
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

@app.post("/registro")
def crear_usuario(usuario: UsuarioRegistro):

    conn = None
    cursor = None

    try:

        conn = conectar()
        cursor = conn.cursor()

        # Verificar si el usuario ya existe
        cursor.execute("""
            SELECT id_usuario
            FROM usuarios
            WHERE nombre = %s;
        """, (usuario.nombre,))

        if cursor.fetchone():
            raise HTTPException(
                status_code=400,
                detail="El usuario ya existe"
            )

        # Encriptar contraseña
        password_hash = hash_password(usuario.password)

        # Insertar usuario
        cursor.execute("""
            INSERT INTO usuarios(nombre, password)
            VALUES(%s, %s)
            RETURNING id_usuario;
        """, (
            usuario.nombre,
            password_hash
        ))

        nuevo_id = cursor.fetchone()[0]

        conn.commit()

        return {
            "mensaje": "Usuario creado",
            "id_usuario": nuevo_id
        }

    except HTTPException:
        raise

    except Exception as e:
        print("Error:", repr(e))

        raise HTTPException(
            status_code=500,
            detail=f"Error al crear usuario: {str(e)}"
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


#REGISTRO 
@app.post("/login")

def login(
        form_data: OAuth2PasswordRequestForm = Depends()
):

    conn = None
    cursor = None

    try:

        conn = conectar()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT 
                id_usuario,
                nombre,
                password
            FROM usuarios
            WHERE nombre = %s;
        """, (form_data.username, ))

        fila = cursor.fetchone()

        if fila is None:
            raise HTTPException(
                status_code=401,
                detail="Usuario o contraseña incorrectos"
            )

        id_usuario = fila[0]
        nombre = fila[1]
        password_hash = fila[2]

        if not verify_password(form_data.password, password_hash):
            raise HTTPException(
                status_code=401,
                detail="Usuario o contraseña incorrectos"
            )

        token = create_access_token(
            {
                "sub": nombre,
                "id_usuario": id_usuario
            }
        )

        return {
            "access_token": token,
            "token_type": "bearer"
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

# PRONÓSTICOS

@app.get("/pronosticos")
def obtener_pronosticos(usuario: str = Depends(get_current_user)):

    conn = None
    cursor = None

    try:

        conn = conectar()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                id_pronostico,
                id_partido,
                id_usuario,
                goles_e1,
                goles_e2
            FROM pronostico;
        """)

        filas = cursor.fetchall()

        resultado = []

        for fila in filas:

            resultado.append({
                "id_pronostico": fila[0],
                "id_partido": fila[1],
                "id_usuario": fila[2],
                "goles_e1": fila[3],
                "goles_e2": fila[4]
            })

        return resultado

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener pronósticos: {str(e)}"
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

# LÍDER DEL RANKING

@app.get("/lider")
def obtener_lider(usuario: str = Depends(get_current_user)):

    conn = None
    cursor = None

    try:

        conn = conectar()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                u.nombre,
                COUNT(*) AS aciertos
            FROM usuarios u
            INNER JOIN pronostico p
                ON u.id_usuario = p.id_usuario
            INNER JOIN partidos pa
                ON pa.id_partido = p.id_partido
            WHERE
                p.goles_e1 = pa.goles_e1
                AND
                p.goles_e2 = pa.goles_e2
            GROUP BY u.id_usuario, u.nombre
            ORDER BY aciertos DESC
            LIMIT 1;
        """)

        fila = cursor.fetchone()

        if fila is None:

            return {
                "nombre": "Sin datos",
                "aciertos": 0
            }

        return {
            "nombre": fila[0],
            "aciertos": fila[1]
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener líder: {str(e)}"
        )

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()

# RANKING COMPLETO

@app.get("/ranking")
def obtener_ranking(usuario: str = Depends(get_current_user)):

    conn = None
    cursor = None

    try:

        conn = conectar()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                u.nombre,
                COUNT(*) AS aciertos
            FROM usuarios u
            INNER JOIN pronostico p
                ON u.id_usuario = p.id_usuario
            INNER JOIN partidos pa
                ON pa.id_partido = p.id_partido
            WHERE
                p.goles_e1 = pa.goles_e1
                AND
                p.goles_e2 = pa.goles_e2
            GROUP BY u.id_usuario, u.nombre
            ORDER BY aciertos DESC;
        """)

        filas = cursor.fetchall()
        resultado = []
        for fila in filas:
            resultado.append({
                "nombre": fila[0],
                "aciertos": fila[1]
            })
        return resultado
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error al obtener ranking: {str(e)}"
        )
    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()
#python -m uvicorn API:api --reload --host 0.0.0.0 --port 8000
# o 
#python -m uvicorn API:app --reload --host 0.0.0.0 --port 8000









