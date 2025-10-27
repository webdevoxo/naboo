"""
Tests pour l'app user_mapping.
"""
from django.test import TestCase
from django.contrib.auth.models import User
from user_mapping.models import UserMapping


class UserMappingModelTest(TestCase):
    """Tests pour le modèle UserMapping"""

    def setUp(self):
        """Créer des données de test"""
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )

    def test_create_user_mapping(self):
        """Test de création d'un mapping"""
        mapping = UserMapping.objects.create(
            user=self.user1,
            flowr_user_id=100,
            flowr_username='testuser1'
        )
        
        self.assertEqual(mapping.user, self.user1)
        self.assertEqual(mapping.flowr_user_id, 100)
        self.assertEqual(mapping.flowr_username, 'testuser1')
        self.assertIsNotNone(mapping.created_at)
        self.assertIsNotNone(mapping.updated_at)

    def test_user_mapping_str(self):
        """Test de la représentation string du mapping"""
        mapping = UserMapping.objects.create(
            user=self.user1,
            flowr_user_id=100,
            flowr_username='testuser1'
        )
        
        expected = f"{self.user1.username} → flowr:100 (testuser1)"
        self.assertEqual(str(mapping), expected)

    def test_one_to_one_relationship(self):
        """Test que la relation OneToOne fonctionne"""
        mapping = UserMapping.objects.create(
            user=self.user1,
            flowr_user_id=100,
            flowr_username='testuser1'
        )
        
        # Accès via la relation inverse
        self.assertEqual(self.user1.flowr_mapping, mapping)
        
        # Tentative de créer un second mapping pour le même user devrait échouer
        with self.assertRaises(Exception):
            UserMapping.objects.create(
                user=self.user1,
                flowr_user_id=200,
                flowr_username='testuser1_bis'
            )

    def test_multiple_mappings(self):
        """Test de création de plusieurs mappings"""
        mapping1 = UserMapping.objects.create(
            user=self.user1,
            flowr_user_id=100,
            flowr_username='testuser1'
        )
        mapping2 = UserMapping.objects.create(
            user=self.user2,
            flowr_user_id=200,
            flowr_username='testuser2'
        )
        
        self.assertEqual(UserMapping.objects.count(), 2)
        self.assertNotEqual(mapping1.flowr_user_id, mapping2.flowr_user_id)

    def test_user_without_mapping(self):
        """Test qu'un user sans mapping ne lève pas d'erreur"""
        # user1 n'a pas de mapping
        with self.assertRaises(UserMapping.DoesNotExist):
            _ = self.user1.flowr_mapping
        
        # Mais on peut utiliser hasattr
        self.assertFalse(hasattr(self.user1, 'flowr_mapping') and 
                        UserMapping.objects.filter(user=self.user1).exists())


class UserMappingManagementCommandsTest(TestCase):
    """Tests pour les commandes de management"""
    
    # Note: Ces tests nécessiteraient des fichiers SQL de test
    # Pour l'instant, ils sont laissés comme squelette
    
    def test_create_user_mappings_dry_run(self):
        """Test de create_user_mappings en mode dry-run"""
        # TODO: Implémenter avec un fichier SQL de test
        pass
    
    def test_revert_user_mapping_dry_run(self):
        """Test de revert_user_mapping en mode dry-run"""
        # TODO: Implémenter
        pass



