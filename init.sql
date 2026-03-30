-- Divine Glamé Store - Initialisation PostgreSQL
-- Ce script est exécuté automatiquement au démarrage du conteneur DB

-- Extension pour UUID (optionnel)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Log de démarrage
DO $$
BEGIN
    RAISE NOTICE 'Divine Glamé Store - Base de données initialisée avec succès';
END $$;
