#!/bin/bash
# Script d'installation automatique pour user_mapping
# Usage: ./user_mapping/install.sh

set -e  # Arrêter en cas d'erreur

echo "======================================"
echo "User Mapping - Installation"
echo "======================================"
echo ""

# Couleurs pour les messages
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Configuration de la base de données (à ajuster si nécessaire)
DB_HOST="localhost"
DB_PORT="5506"
DB_USER="naboo_staging"
DB_PASS="naboo_staging"
DB_NAME="naboo_staging"

# Étape 1 : Vérifier les prérequis
echo -e "${YELLOW}[1/5] Vérification des prérequis...${NC}"

if [ ! -f "manage.py" ]; then
    echo -e "${RED}Erreur: manage.py non trouvé. Exécutez ce script depuis la racine du projet.${NC}"
    exit 1
fi

# Vérifier dans user_mapping/data/ en priorité, puis à la racine
USERS_SQL="user_mapping/data/users.sql"
JOB1_SQL="user_mapping/data/job_1.sql"

if [ ! -f "$USERS_SQL" ] && [ ! -f "users.sql" ]; then
    echo -e "${YELLOW}⚠ Fichier users.sql non trouvé.${NC}"
    echo "Veuillez placer users.sql dans user_mapping/data/ ou à la racine du projet."
    read -p "Continuer quand même? (o/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Oo]$ ]]; then
        exit 1
    fi
elif [ -f "users.sql" ]; then
    USERS_SQL="users.sql"
fi

if [ ! -f "$JOB1_SQL" ] && [ ! -f "job_1.sql" ]; then
    echo -e "${YELLOW}⚠ Fichier job_1.sql non trouvé.${NC}"
    echo "Veuillez placer job_1.sql dans user_mapping/data/ ou à la racine du projet."
    read -p "Continuer quand même? (o/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Oo]$ ]]; then
        exit 1
    fi
elif [ -f "job_1.sql" ]; then
    JOB1_SQL="job_1.sql"
fi

echo -e "${GREEN}✓ Prérequis vérifiés${NC}"
echo ""

# Étape 2 : Créer les migrations Django
echo -e "${YELLOW}[2/5] Création des migrations Django...${NC}"
python manage.py makemigrations user_mapping || {
    echo -e "${RED}Erreur lors de la création des migrations${NC}"
    exit 1
}
python manage.py migrate user_mapping || {
    echo -e "${RED}Erreur lors de l'application des migrations${NC}"
    exit 1
}
echo -e "${GREEN}✓ Migrations créées et appliquées${NC}"
echo ""

# Étape 3 : Ajouter les colonnes à la table Jobs
echo -e "${YELLOW}[3/5] Ajout des colonnes à la table Jobs...${NC}"
echo "Connexion à MySQL: $DB_HOST:$DB_PORT/$DB_NAME"

# Vérifier si mysql est disponible
if ! command -v mysql &> /dev/null; then
    echo -e "${RED}Erreur: mysql n'est pas installé ou pas dans le PATH${NC}"
    echo "Veuillez exécuter manuellement:"
    echo "mysql -h $DB_HOST -P $DB_PORT -u $DB_USER -p$DB_PASS $DB_NAME < user_mapping/migrations/add_flowr_fields_to_jobs.sql"
    exit 1
fi

mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASS" "$DB_NAME" < user_mapping/migrations/add_flowr_fields_to_jobs.sql || {
    echo -e "${RED}Erreur lors de l'ajout des colonnes${NC}"
    echo "Vérifiez vos identifiants MySQL dans le script."
    exit 1
}
echo -e "${GREEN}✓ Colonnes ajoutées à la table Jobs${NC}"
echo ""

# Étape 4 : Créer les mappings utilisateurs
echo -e "${YELLOW}[4/5] Création des mappings utilisateurs...${NC}"
if [ -f "$USERS_SQL" ]; then
    echo "Mode dry-run..."
    python manage.py create_user_mappings --sql-file "$USERS_SQL" --dry-run || {
        echo -e "${RED}Erreur lors du dry-run${NC}"
        exit 1
    }
    
    read -p "Créer les mappings maintenant? (o/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Oo]$ ]]; then
        python manage.py create_user_mappings --sql-file "$USERS_SQL" || {
            echo -e "${RED}Erreur lors de la création des mappings${NC}"
            exit 1
        }
        echo -e "${GREEN}✓ Mappings utilisateurs créés${NC}"
    else
        echo -e "${YELLOW}⊘ Création des mappings ignorée${NC}"
    fi
else
    echo -e "${YELLOW}⊘ users.sql non trouvé, étape ignorée${NC}"
fi
echo ""

# Étape 5 : Mettre à jour les Jobs
echo -e "${YELLOW}[5/5] Mise à jour des Jobs...${NC}"
if [ -f "$JOB1_SQL" ]; then
    echo "Mode dry-run..."
    python manage.py update_jobs_mappings --sql-file "$JOB1_SQL" --dry-run || {
        echo -e "${RED}Erreur lors du dry-run${NC}"
        exit 1
    }
    
    read -p "Mettre à jour les Jobs maintenant? (o/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Oo]$ ]]; then
        python manage.py update_jobs_mappings --sql-file "$JOB1_SQL" || {
            echo -e "${RED}Erreur lors de la mise à jour des Jobs${NC}"
            exit 1
        }
        echo -e "${GREEN}✓ Jobs mis à jour${NC}"
    else
        echo -e "${YELLOW}⊘ Mise à jour des Jobs ignorée${NC}"
    fi
else
    echo -e "${YELLOW}⊘ job_1.sql non trouvé, étape ignorée${NC}"
fi
echo ""

# Résumé
echo "======================================"
echo -e "${GREEN}Installation terminée !${NC}"
echo "======================================"
echo ""
echo "Vérification:"
echo "  python manage.py shell -c \"from user_mapping.models import UserMapping; print(f'Mappings: {UserMapping.objects.count()}')\""
echo ""
echo "Interface admin:"
echo "  python manage.py runserver"
echo "  → http://localhost:8000/admin/"
echo ""
echo "Documentation:"
echo "  - user_mapping/QUICK_START.md"
echo "  - user_mapping/README.md"
echo ""

