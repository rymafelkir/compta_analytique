"""
Commande Django : python manage.py load_demo
Insère 10 devis de démonstration variés pour tester l'application.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from compta.models import Devis
from decimal import Decimal
import datetime


DEMO_DATA = [
    {
        'client': 'SARL Construct-Plus',
        'produit': 'Béton armé B25 – Dalle fondation',
        'description': 'Fourniture et pose de béton armé pour fondations bâtiment R+3',
        'statut': 'accepte',
        'quantite': Decimal('500'),
        'prix_unitaire': Decimal('4800'),
        'cout_variable_unit': Decimal('3100'),
        'charges_fixes': Decimal('280000'),
    },
    {
        'client': 'Groupe Énergies Algérie',
        'produit': 'Audit Énergétique Industriel',
        'description': 'Mission complète d\'audit énergétique sur 3 sites industriels',
        'statut': 'envoye',
        'quantite': Decimal('1'),
        'prix_unitaire': Decimal('850000'),
        'cout_variable_unit': Decimal('320000'),
        'charges_fixes': Decimal('150000'),
    },
    {
        'client': 'Pharmacie Centrale Est',
        'produit': 'Logiciel de Gestion Officine',
        'description': 'Licence annuelle + formation + support technique',
        'statut': 'accepte',
        'quantite': Decimal('12'),
        'prix_unitaire': Decimal('45000'),
        'cout_variable_unit': Decimal('8000'),
        'charges_fixes': Decimal('200000'),
    },
    {
        'client': 'Hôtel Sheraton Alger',
        'produit': 'Prestation Traiteur – Événement',
        'description': 'Cocktail dînatoire 400 personnes – Gala annuel',
        'statut': 'brouillon',
        'quantite': Decimal('400'),
        'prix_unitaire': Decimal('3500'),
        'cout_variable_unit': Decimal('2200'),
        'charges_fixes': Decimal('180000'),
    },
    {
        'client': 'Université USTHB',
        'produit': 'Formation Bureautique Avancée',
        'description': 'Formation 80 agents administratifs – 3 jours',
        'statut': 'accepte',
        'quantite': Decimal('80'),
        'prix_unitaire': Decimal('9500'),
        'cout_variable_unit': Decimal('3800'),
        'charges_fixes': Decimal('95000'),
    },
    {
        'client': 'Auto-École Conduite Pro',
        'produit': 'Application Mobile Gestion',
        'description': 'Développement app iOS/Android + backend API',
        'statut': 'envoye',
        'quantite': Decimal('1'),
        'prix_unitaire': Decimal('1200000'),
        'cout_variable_unit': Decimal('700000'),
        'charges_fixes': Decimal('350000'),
    },
    {
        'client': 'Coopérative Agricole Mitidja',
        'produit': 'Semences Certifiées Blé Dur',
        'description': 'Fourniture semences Haut Rendement – Campagne 2025',
        'statut': 'refuse',
        'quantite': Decimal('2000'),
        'prix_unitaire': Decimal('980'),
        'cout_variable_unit': Decimal('750'),
        'charges_fixes': Decimal('680000'),
    },
    {
        'client': 'EPIC Transport Urbain',
        'produit': 'Maintenance Préventive Flotte Bus',
        'description': 'Contrat annuel 45 véhicules – Révision + pièces',
        'statut': 'accepte',
        'quantite': Decimal('45'),
        'prix_unitaire': Decimal('85000'),
        'cout_variable_unit': Decimal('52000'),
        'charges_fixes': Decimal('420000'),
    },
    {
        'client': 'Résidence Les Oliviers',
        'produit': 'Système de Sécurité Intégré',
        'description': 'Vidéosurveillance 32 caméras + contrôle d\'accès + alarme',
        'statut': 'brouillon',
        'quantite': Decimal('1'),
        'prix_unitaire': Decimal('680000'),
        'cout_variable_unit': Decimal('420000'),
        'charges_fixes': Decimal('85000'),
    },
    {
        'client': 'Boulangerie Industrielle SPA',
        'produit': 'Farine de Blé Type 55 – Livraison mensuelle',
        'description': 'Contrat approvisionnement mensuel 12 mois',
        'statut': 'accepte',
        'quantite': Decimal('15000'),
        'prix_unitaire': Decimal('120'),
        'cout_variable_unit': Decimal('95'),
        'charges_fixes': Decimal('180000'),
    },
]


class Command(BaseCommand):
    help = 'Charge des données de démonstration dans la base de données'

    def add_arguments(self, parser):
        parser.add_argument('--flush', action='store_true', help='Supprimer tous les devis existants avant import')

    def handle(self, *args, **options):
        if options['flush']:
            count = Devis.objects.count()
            Devis.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'  {count} devis supprimés.'))

        created = 0
        base_date = timezone.now() - datetime.timedelta(days=90)

        for i, data in enumerate(DEMO_DATA):
            if Devis.objects.filter(client=data['client'], produit=data['produit']).exists():
                self.stdout.write(f'  ⏭  Ignoré (existe) : {data["client"]}')
                continue
            d = Devis(**data)
            d.date_creation = base_date + datetime.timedelta(days=i * 9)
            d.save()
            rentable = '✅' if d.est_rentable else '❌'
            self.stdout.write(f'  {rentable} Créé : {d.numero} — {d.client} (RN={float(d.resultat_net):+,.0f} DA)')
            created += 1

        self.stdout.write(self.style.SUCCESS(f'\n✔ {created} devis de démonstration chargés avec succès.'))