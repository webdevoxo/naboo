-- Migration SQL pour supprimer les champs flowr_job_id et flowr_user_id de la table Jobs
-- À utiliser pour réverter la migration add_flowr_fields_to_jobs.sql

-- Supprimer les index
DROP INDEX IF EXISTS idx_jobs_flowr_job_id ON Jobs;
DROP INDEX IF EXISTS idx_jobs_flowr_user_id ON Jobs;

-- Supprimer les colonnes
ALTER TABLE Jobs DROP COLUMN IF EXISTS flowr_job_id;
ALTER TABLE Jobs DROP COLUMN IF EXISTS flowr_user_id;



