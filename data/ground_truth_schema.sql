-- Ground-Truth Database Schema for NanoSort AI Training Center
-- SQLite Database for storing labeled images and AI predictions

-- Table: ground_truth
-- Stores manually labeled images (from Google Photos albums)
CREATE TABLE IF NOT EXISTS ground_truth (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_path TEXT UNIQUE NOT NULL,
    label TEXT NOT NULL CHECK(label IN ('Produkt', 'Privat', 'Unsicher')),
    confidence REAL DEFAULT 1.0 CHECK(confidence >= 0.0 AND confidence <= 1.0),
    source TEXT,  -- e.g., "Google Album: Produktfotos Coaching"
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- Table: predictions
-- Stores AI model predictions for comparison with ground truth
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_path TEXT NOT NULL,
    model_name TEXT NOT NULL,  -- 'moondream', 'gpt4v', etc.
    predicted_label TEXT NOT NULL CHECK(predicted_label IN ('Produkt', 'Privat', 'Unsicher')),
    confidence REAL,
    reasoning TEXT,  -- Optional: AI's explanation
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (image_path) REFERENCES ground_truth(image_path) ON DELETE CASCADE
);

-- Table: batch_tests
-- Stores results of batch evaluation runs
CREATE TABLE IF NOT EXISTS batch_tests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name TEXT NOT NULL,
    batch_size INTEGER NOT NULL,
    accuracy REAL,
    precision_produkt REAL,
    precision_privat REAL,
    recall_produkt REAL,
    recall_privat REAL,
    f1_produkt REAL,
    f1_privat REAL,
    true_positives INTEGER,
    false_positives INTEGER,
    true_negatives INTEGER,
    false_negatives INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_gt_label ON ground_truth(label);
CREATE INDEX IF NOT EXISTS idx_pred_model ON predictions(model_name);
CREATE INDEX IF NOT EXISTS idx_pred_created ON predictions(created_at);
CREATE INDEX IF NOT EXISTS idx_batch_created ON batch_tests(created_at);

-- View: Latest predictions per image
CREATE VIEW IF NOT EXISTS latest_predictions AS
SELECT 
    p.*,
    gt.label AS ground_truth_label,
    CASE 
        WHEN p.predicted_label = gt.label THEN 1 
        ELSE 0 
    END AS is_correct
FROM predictions p
INNER JOIN ground_truth gt ON p.image_path = gt.image_path
WHERE p.id IN (
    SELECT MAX(id) 
    FROM predictions 
    GROUP BY image_path, model_name
);
