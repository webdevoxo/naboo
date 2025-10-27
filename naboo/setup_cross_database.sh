#!/bin/bash

# Script d'installation automatique du système cross-database
# Pour le projet Naboo

set -e  # Arrêter en cas d'erreur

# Couleurs pour l'affichage
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}  Naboo Cross-Database Setup${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""

# Vérifier que nous sommes dans le bon répertoire
if [ ! -f "manage.py" ]; then
    echo -e "${RED}❌ Erreur: manage.py non trouvé${NC}"
    echo -e "${RED}   Veuillez exécuter ce script depuis le répertoire racine du projet${NC}"
    exit 1
fi

# Étape 1: Vérifier Docker
echo -e "${YELLOW}[1/6] Vérification de Docker...${NC}"
if ! docker ps &> /dev/null; then
    echo -e "${RED}❌ Docker n'est pas démarré ou inaccessible${NC}"
    echo -e "${YELLOW}   Démarrez Docker Desktop et réessayez${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker OK${NC}"
echo ""

# Étape 2: Démarrer les conteneurs
echo -e "${YELLOW}[2/6] Démarrage des conteneurs Docker...${NC}"
docker-compose up -d
sleep 5  # Attendre que les conteneurs soient prêts
echo -e "${GREEN}✓ Conteneurs démarrés${NC}"
echo ""

# Étape 3: Vérifier que flowr_prod.sql.gz existe
echo -e "${YELLOW}[3/6] Vérification du fichier flowr_prod.sql.gz...${NC}"
FLOWR_FILE="$HOME/Desktop/flowr_prod.sql.gz"
if [ ! -f "$FLOWR_FILE" ]; then
    echo -e "${YELLOW}⚠  Fichier non trouvé: $FLOWR_FILE${NC}"
    echo -e "${YELLOW}   Cherchons ailleurs...${NC}"
    
    # Chercher dans le répertoire courant
    if [ -f "flowr_prod.sql.gz" ]; then
        FLOWR_FILE="flowr_prod.sql.gz"
        echo -e "${GREEN}✓ Trouvé dans le répertoire courant${NC}"
    else
        echo -e "${RED}❌ flowr_prod.sql.gz non trouvé${NC}"
        echo -e "${YELLOW}   Options:${NC}"
        echo -e "${YELLOW}   1. Placez le fichier sur le Desktop${NC}"
        echo -e "${YELLOW}   2. Placez le fichier dans le répertoire du projet${NC}"
        echo -e "${YELLOW}   3. Importez manuellement avec:${NC}"
        echo -e "${YELLOW}      gunzip -c /path/to/flowr_prod.sql.gz | docker exec -i naboo-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db${NC}"
        read -p "Voulez-vous continuer sans importer flowr_db? (y/N) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
        SKIP_IMPORT=true
    fi
else
    echo -e "${GREEN}✓ Fichier trouvé: $FLOWR_FILE${NC}"
fi
echo ""

# Étape 4: Importer flowr_prod.sql.gz
if [ "$SKIP_IMPORT" != "true" ]; then
    echo -e "${YELLOW}[4/6] Import de flowr_db (cela peut prendre plusieurs minutes)...${NC}"
    echo -e "${YELLOW}   Taille du fichier: $(du -h "$FLOWR_FILE" | cut -f1)${NC}"
    
    if gunzip -c "$FLOWR_FILE" | docker exec -i pythonproject-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db; then
        echo -e "${GREEN}✓ Import terminé${NC}"
        
        # Vérifier le nombre de jobs importés
        JOB_COUNT=$(docker exec pythonproject-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -sN -e "SELECT COUNT(*) FROM job" 2>/dev/null || echo "0")
        USER_COUNT=$(docker exec pythonproject-flowr_db-1 mariadb -u flowr_db -pflowr_db flowr_db -sN -e "SELECT COUNT(*) FROM users" 2>/dev/null || echo "0")
        
        echo -e "${GREEN}   - Jobs importés: $JOB_COUNT${NC}"
        echo -e "${GREEN}   - Utilisateurs importés: $USER_COUNT${NC}"
    else
        echo -e "${RED}❌ Erreur lors de l'import${NC}"
        echo -e "${YELLOW}   Consultez job_relations/INSTALLATION.md pour le dépannage${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}[4/6] Import de flowr_db ignoré${NC}"
fi
echo ""

# Étape 5: Tester la configuration Django
echo -e "${YELLOW}[5/6] Test de la configuration Django...${NC}"
if python manage.py check &> /dev/null || python3 manage.py check &> /dev/null; then
    echo -e "${GREEN}✓ Configuration Django OK${NC}"
else
    echo -e "${RED}❌ Erreur de configuration Django${NC}"
    echo -e "${YELLOW}   Installez les dépendances: pip install -r requirements.txt${NC}"
fi
echo ""

# Étape 6: Tester le système cross-database
echo -e "${YELLOW}[6/6] Test du système cross-database...${NC}"
PYTHON_CMD="python"
if ! command -v python &> /dev/null; then
    PYTHON_CMD="python3"
fi

if $PYTHON_CMD manage.py test_cross_database; then
    echo -e "${GREEN}✓ Tests cross-database OK${NC}"
else
    echo -e "${YELLOW}⚠  Tests partiellement réussis${NC}"
fi
echo ""

# Résumé final
echo -e "${GREEN}=========================================${NC}"
echo -e "${GREEN}  Installation terminée!${NC}"
echo -e "${GREEN}=========================================${NC}"
echo ""
echo -e "${YELLOW}Prochaines étapes:${NC}"
echo ""
echo -e "1. ${GREEN}Créer les mappings utilisateurs:${NC}"
echo -e "   $PYTHON_CMD manage.py create_user_mappings"
echo ""
echo -e "2. ${GREEN}Tester dans le shell Django:${NC}"
echo -e "   $PYTHON_CMD manage.py shell"
echo -e "   >>> from job_relations.models import JobRelation"
echo -e "   >>> job = JobRelation.objects.filter(flowr_job_id__isnull=False).first()"
echo -e "   >>> print(job.flowr_job)"
echo ""
echo -e "3. ${GREEN}Lancer le serveur:${NC}"
echo -e "   $PYTHON_CMD manage.py runserver"
echo -e "   Puis ouvrir: http://localhost:8000/admin/job_relations/"
echo ""
echo -e "${YELLOW}Documentation:${NC}"
echo -e "  - Quick Start: job_relations/QUICKSTART.md"
echo -e "  - Installation: job_relations/INSTALLATION.md"
echo -e "  - API Docs: job_relations/README.md"
echo ""
echo -e "${GREEN}=========================================${NC}"

