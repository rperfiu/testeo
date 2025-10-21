# 🧪 Guía rápida: unittest discover (Python)

## 🧠 ¿Qué hace?
El comando `unittest discover` busca automáticamente todos los archivos de test y los ejecuta.  
Ideal para proyectos con muchos módulos y carpetas.

---

## ⚙️ Sintaxis general

```bash
python -m unittest discover [opciones]
```

| Opción | Descripción | Ejemplo |
|---------|--------------|----------|
| `-s` / `--start-directory` | Carpeta donde empezar a buscar los tests | `-s tests` |
| `-p` / `--pattern` | Patrón de nombres de archivos de test | `-p "test_*.py"` |
| `-t` / `--top-level-directory` | Directorio raíz del proyecto (normalmente no se usa) | `-t .` |
| `-v` | Modo detallado (verbose) | `-v` |

---

## 📁 Ejemplo de estructura típica

```
Proyecto_Chatbot_Oliva/
├── app/
├── tests/
│   ├── test_funciones_datos.py
│   ├── test_funciones_redis.py
│   └── test_funciones_ollama.py
└── main.py
```

---

## ▶️ Comandos más usados

### 🔹 Ejecutar todos los tests del proyecto
```bash
python -m unittest discover -s tests -v
```

### 🔹 Cambiar el patrón de búsqueda
```bash
python -m unittest discover -s tests -p "pruebas_*.py" -v
```

### 🔹 Ejecutar un archivo de test concreto
```bash
python -m unittest tests.test_funciones_datos -v
```

### 🔹 Ejecutar una clase de test específica
```bash
python -m unittest tests.test_funciones_datos.TestFuncionesDatos -v
```

### 🔹 Ejecutar un método de test concreto
```bash
python -m unittest tests.test_funciones_datos.TestFuncionesDatos.test_str_to_bool -v
```

---

## 📊 Interpretar los resultados

| Símbolo | Significado |
|----------|--------------|
| ✅ `ok` | El test pasó correctamente |
| ❌ `FAIL` | El test falló (error en comparación esperada) |
| 💥 `ERROR` | El test no se pudo ejecutar (problema en el código o entorno) |
| ⚪ `skipped` | El test fue omitido (decorador `@unittest.skip`) |

Ejemplo de salida:
```
test_str_to_bool (test_funciones_datos.TestFuncionesDatos) ... ok
test_lista_bullet_points (test_funciones_datos.TestFuncionesDatos) ... FAIL

======================================================================
FAIL: test_lista_bullet_points (test_funciones_datos.TestFuncionesDatos)
AssertionError: '- Playa\n- Montaña' != '- Playa\n-Montaña'

----------------------------------------------------------------------
Ran 3 tests in 0.002s
FAILED (failures=1)
```

---

## 🧰 Trucos útiles

### 📁 Ejecutar tests desde una subcarpeta
```bash
cd tests
python -m unittest discover
```

### 🚀 Mostrar solo fallos (Windows)
```bash
python -m unittest discover -s tests -v 2>&1 | find "FAIL"
```

### 🚀 Mostrar solo fallos (Linux/Mac)
```bash
python -m unittest discover -s tests -v | grep FAIL
```

### 🧩 Crear un archivo `__init__.py`
Si tu carpeta `tests/` no tiene un `__init__.py`, añádelo vacío para garantizar que `unittest` pueda importar los módulos correctamente.

---

## 💡 Consejo extra
Puedes añadir este *alias* en tu `Makefile` o script de despliegue:

```makefile
test:
	python -m unittest discover -s tests -v
```

Así podrás correr los tests simplemente con:
```bash
make test
```
