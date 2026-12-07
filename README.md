# Blog CMS — API de administración (FastAPI)

Implementación del servicio **Administración del Blog** del diseño preliminar API-First.
No entrega contenido a los visitantes: solo el administrador inicia sesión y crea,
edita, publica/despublica y elimina entradas. Guarda en la tabla `posts`, la misma que
lee el blog público.

## Ejecutar en local

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements-dev.txt

cp .env.example .env                 # y cambia ADMIN_PASSWORD y SESSION_SECRET
python -m uvicorn main:app --reload
```

- Documentación interactiva (Swagger UI): <http://localhost:8000/docs>
- Sin `ADMIN_PASSWORD` y `SESSION_SECRET` la aplicación **no arranca** (a propósito).

### Probar con HTTPie (en una segunda terminal)

`--session=cms` guarda la cookie entre llamadas.

```bash
python -m httpie --session=cms POST localhost:8000/api/v1/admin/login password=TU_CONTRASEÑA

python -m httpie --session=cms -v POST localhost:8000/api/v1/admin/posts \
    slug=hola-mundo title="Hola mundo" excerpt="Primer post" content="Contenido" \
    tags:='["api"]' published:=false readingTime="2 min"

python -m httpie --session=cms GET localhost:8000/api/v1/admin/posts published==false
```

### Pruebas automáticas

```bash
python -m pytest -q          # 90 pruebas: contrato HTTP, reglas de negocio, repositorio y arquitectura
python -m ruff check .       # estilo y errores comunes
```

## Contrato

Todas las rutas cuelgan de `/api/v1/admin`. Las de `/posts` exigen la cookie `cms_session`.
Los errores siempre salen como `{"error": "...", "status": N}` y toda respuesta lleva `X-API-Version: 1`.

| Método | Ruta | Sesión | Códigos |
|---|---|---|---|
| POST | `/login` | No | 200 · 400 · 401 |
| POST | `/logout` | No | 200 |
| GET | `/posts` (`?published=`, `?tag=`) | Sí | 200 · 400 · 401 |
| POST | `/posts` | Sí | 201 (+ `Location`) · 400 · 401 |
| GET | `/posts/{slug}` | Sí | 200 · 401 · 404 |
| PUT | `/posts/{slug}` | Sí | 200 · 400 · 401 · 404 |
| DELETE | `/posts/{slug}` | Sí | 200 · 401 · 404 |

Reglas del diseño que el servicio hace cumplir:
- `slug` en kebab-case, único e **inmutable** (no se acepta en el PUT).
- Campos de solo lectura (`id`, `date`, `created_at`, `updated_at`) no se pueden enviar.
- El listado no incluye `content` (lo filtra `response_model`); el detalle sí.
- En el JSON el tiempo de lectura se llama `readingTime`; en la base, `reading_time`.

## Desplegar en Vercel

Vercel detecta `main.py` con `app = FastAPI()` y usa `requirements.txt`.

1. Sube esta carpeta a un repositorio de GitHub e impórtalo en vercel.com.
2. **Crea una base Postgres** (Vercel → Storage → Neon) y copia su URL. SQLite no sirve en
   Vercel porque el disco no es persistente.
3. En *Settings → Environment Variables* define: `ADMIN_PASSWORD`, `SESSION_SECRET`,
   `DATABASE_URL` (la URL de Postgres). Deja `COOKIE_SECURE` sin definir (por defecto `true`, HTTPS).
4. Deploy. La tabla `posts` se crea sola al primer arranque.

## Arquitectura (hexagonal ligera)

Las dependencias apuntan siempre hacia el centro. El negocio no sabe qué es HTTP ni SQL.

```
          HTTP                                              SQLite / Postgres
            │                                                      ▲
   ┌────────▼────────┐    ┌──────────────────┐    ┌───────────────┴──────────┐
   │ api             │ →  │ application      │ ←  │ infrastructure           │
   │ routers,        │    │ PostService      │    │ SqlAlchemyPostRepository │
   │ esquemas,       │    │ AuthService      │    │ HmacSesiones, config, db │
   │ errores→HTTP    │    │ puertos (Protocol)│   └──────────────────────────┘
   └────────┬────────┘    └────────┬─────────┘            implementa los puertos
            └──────────────►  domain  ◄──────────────────┘
                          Post, reglas, errores
```

```
main.py                         app, versión de la API, /health, OpenAPI sin 422
app/domain/                     Post (entidad), NuevoPost/CambiosPost, reglas (slug, tags, longitudes), errores
app/application/ports.py        PostRepository, EmisorDeSesion (interfaces)
app/application/services.py     PostService (casos de uso) y AuthService
app/infrastructure/             orm.py, post_repository.py, session_tokens.py, config.py, db.py
app/api/                        schemas.py, errors.py (error de dominio → código HTTP), routers/
app/api/dependencies.py         raíz de composición: une puertos con adaptadores
tests/test_admin_api.py         contrato HTTP completo (cada código del diseño)
tests/unit/                     dominio, servicios con repositorio falso, repositorio real, regla de dependencia
```

**Cómo viaja un dato** (`POST /posts`): router → valida el JSON con Pydantic → `PostService.crear` →
`Post.crear` aplica las reglas del dominio → `PostRepository.agregar` (puerto) → `SqlAlchemyPostRepository`
guarda en la tabla `posts` → vuelve el `Post` → el router responde `201` con `Location`.
Si el slug ya existe, el adaptador lanza `SlugDuplicado` y `api/errors.py` lo traduce a `400`.

Para cambiar de base de datos solo se escribe otro adaptador y se cambia `get_post_service`.

## Rutas públicas (para el sitio)

El sitio público lee las entradas sin sesión:

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/v1/posts` | Lista solo entradas publicadas (`?tag=`, `?q=`). |
| GET | `/api/v1/posts/{slug}` | Una entrada publicada. Un borrador responde 404. |

Las rutas de administración siguen en `/api/v1/admin/...` y requieren sesión.
