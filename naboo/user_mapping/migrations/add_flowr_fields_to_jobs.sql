-- Migration SQL pour ajouter les champs flowr_job_id et flowr_user_id à la table Jobs
-- À exécuter manuellement car le modèle Jobs a managed = False

-- Ajouter la colonne flowr_job_id
ALTER TABLE Jobs 
ADD COLUMN flowr_job_id INT NULL COMMENT 'ID du job dans flowr';

-- Ajouter la colonne flowr_user_id
ALTER TABLE Jobs 
ADD COLUMN flowr_user_id INT NULL COMMENT 'ID du créateur dans flowr';

-- Créer des index pour améliorer les performances
CREATE INDEX idx_jobs_flowr_job_id ON Jobs(flowr_job_id);
CREATE INDEX idx_jobs_flowr_user_id ON Jobs(flowr_user_id);



