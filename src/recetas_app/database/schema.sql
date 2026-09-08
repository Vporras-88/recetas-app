-- Esquema de la base de datos de la app de recetas.
-- Se ejecuta al arrancar la aplicación si las tablas no existen todavía.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categoria (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS receta (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre                  TEXT NOT NULL,
    descripcion             TEXT,
    categoria_id            INTEGER,
    tiempo_preparacion_min  INTEGER,
    porciones               INTEGER,
    dificultad              TEXT CHECK (dificultad IN ('fácil', 'media', 'difícil')),
    tipo_comida             TEXT CHECK (tipo_comida IN ('desayuno', 'almuerzo', 'cena')),
    favorita                INTEGER NOT NULL DEFAULT 0 CHECK (favorita IN (0, 1)),
    foto                    TEXT,
    fecha_creacion          TEXT NOT NULL,
    FOREIGN KEY (categoria_id) REFERENCES categoria (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS ingrediente (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS receta_ingrediente (
    receta_id      INTEGER NOT NULL,
    ingrediente_id INTEGER NOT NULL,
    cantidad       REAL,
    unidad         TEXT,
    PRIMARY KEY (receta_id, ingrediente_id),
    FOREIGN KEY (receta_id) REFERENCES receta (id) ON DELETE CASCADE,
    FOREIGN KEY (ingrediente_id) REFERENCES ingrediente (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS paso (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    receta_id     INTEGER NOT NULL,
    numero_orden  INTEGER NOT NULL,
    descripcion   TEXT NOT NULL,
    FOREIGN KEY (receta_id) REFERENCES receta (id) ON DELETE CASCADE
);
