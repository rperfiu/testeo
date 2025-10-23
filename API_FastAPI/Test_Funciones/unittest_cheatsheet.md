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
python -m unittest discover -s Test_Funciones -v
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
