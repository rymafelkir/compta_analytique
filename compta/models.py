from django.db import models
from django.utils import timezone


class Devis(models.Model):
    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('envoye', 'Envoyé'),
        ('accepte', 'Accepté'),
        ('refuse', 'Refusé'),
    ]

    # Identification
    numero        = models.CharField(max_length=20, unique=True, blank=True)
    client        = models.CharField(max_length=200)
    produit       = models.CharField(max_length=200)
    description   = models.TextField(blank=True)
    date_creation = models.DateTimeField(default=timezone.now)
    statut        = models.CharField(max_length=20, choices=STATUT_CHOICES, default='brouillon')

    # Paramètres économiques
    quantite          = models.DecimalField(max_digits=12, decimal_places=2)
    prix_unitaire     = models.DecimalField(max_digits=12, decimal_places=2)
    cout_variable_unit = models.DecimalField(max_digits=12, decimal_places=2)
    charges_fixes     = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'Devis'
        verbose_name_plural = 'Devis'

    def save(self, *args, **kwargs):
        if not self.numero:
            last = Devis.objects.order_by('-id').first()
            next_id = (last.id + 1) if last else 1
            self.numero = f'DEV-{timezone.now().year}-{next_id:04d}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.numero} – {self.client}'

    # ── Métriques calculées ──────────────────────────────────────────────────

    @property
    def ca(self):
        return self.prix_unitaire * self.quantite

    @property
    def cout_variable_total(self):
        return self.cout_variable_unit * self.quantite

    @property
    def mscv(self):
        return self.ca - self.cout_variable_total

    @property
    def taux_mscv(self):
        if self.ca == 0:
            return 0
        return (self.mscv / self.ca) * 100

    @property
    def resultat_net(self):
        return self.mscv - self.charges_fixes

    @property
    def seuil_rentabilite_da(self):
        if self.taux_mscv == 0:
            return 0
        return float(self.charges_fixes) / (float(self.taux_mscv) / 100)

    @property
    def seuil_rentabilite_unites(self):
        marge_unit = self.prix_unitaire - self.cout_variable_unit
        if marge_unit == 0:
            return 0
        return float(self.charges_fixes) / float(marge_unit)

    @property
    def point_mort_jours(self):
        if self.ca == 0:
            return 0
        return (float(self.seuil_rentabilite_da) / float(self.ca)) * 360

    @property
    def marge_securite(self):
        return float(self.ca) - float(self.seuil_rentabilite_da)

    @property
    def indice_securite(self):
        if self.ca == 0:
            return 0
        return (self.marge_securite / float(self.ca)) * 100

    @property
    def levier_operationnel(self):
        if self.resultat_net == 0:
            return 0
        return float(self.mscv) / float(self.resultat_net)

    @property
    def est_rentable(self):
        return self.resultat_net > 0

    @property
    def badge_statut(self):
        return 'success' if self.est_rentable else 'danger'

    # ── Données JSON pour les graphiques ────────────────────────────────────

    def get_chart_data(self):
        """Données pour le graphique de rentabilité classique (droites linéaires)."""
        q_max = float(self.quantite) * 1.5
        step = q_max / 20
        labels, ca_data, ct_data = [], [], []
        q = 0
        while q <= q_max:
            labels.append(round(q, 1))
            ca_data.append(round(float(self.prix_unitaire) * q, 2))
            ct_data.append(round(float(self.cout_variable_unit) * q + float(self.charges_fixes), 2))
            q += step
        return {
            'labels': labels,
            'ca': ca_data,
            'ct': ct_data,
            'sr_x': round(float(self.seuil_rentabilite_unites), 2),
            'sr_y': round(float(self.seuil_rentabilite_da), 2),
        }

    def get_radar_data(self):
        return {
            'ca':   round(float(self.ca), 2),
            'cv':   round(float(self.cout_variable_total), 2),
            'mscv': round(float(self.mscv), 2),
            'cf':   round(float(self.charges_fixes), 2),
            'rn':   round(float(self.resultat_net), 2),
        }


class CentreAnalyse(models.Model):
    nom = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.nom


class Compte(models.Model):
    CLASSE_CHOICES = [(i, f'Classe {i}') for i in range(1, 8)]
    TYPE_CHARGE_CHOICES = [
        ('variable', 'Charge Variable'),
        ('fixe', 'Charge Fixe'),
        ('neutre', 'Neutre'),
    ]

    code = models.CharField(max_length=20, unique=True)
    libelle = models.CharField(max_length=200)
    classe = models.PositiveSmallIntegerField(choices=CLASSE_CHOICES)
    type_charge = models.CharField(max_length=20, choices=TYPE_CHARGE_CHOICES, default='neutre')
    centre_analyse = models.ForeignKey(CentreAnalyse, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code} - {self.libelle}'


class ChargeIndirecte(models.Model):
    NATURE_CHOICES = [
        ('fixe', 'Fixe'),
        ('variable', 'Variable'),
    ]

    libelle = models.CharField(max_length=200)
    montant = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    nature = models.CharField(max_length=10, choices=NATURE_CHOICES, default='fixe')
    centre_analyse = models.ForeignKey(CentreAnalyse, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        verbose_name = 'Charge Indirecte'
        verbose_name_plural = 'Charges Indirectes'

    def __str__(self):
        return f'{self.libelle} ({self.nature})'


class MatierePremiere(models.Model):
    reference = models.CharField(max_length=40, unique=True)
    nom = models.CharField(max_length=200)
    cout_unitaire = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    unite = models.CharField(max_length=20, default='u')

    class Meta:
        ordering = ['reference']

    def __str__(self):
        return f'{self.reference} - {self.nom}'


class MainOeuvre(models.Model):
    description = models.CharField(max_length=200)
    taux_horaire = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    centre_analyse = models.ForeignKey(CentreAnalyse, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f'{self.description} ({self.taux_horaire} DA/h)'


class Produit(models.Model):
    reference = models.CharField(max_length=40, unique=True)
    nom = models.CharField(max_length=240)
    prix_vente_propose = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    temps_mod_heures = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    frais_variables_indirects = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # ex: électricité machines, commissions

    class Meta:
        ordering = ['reference']

    def __str__(self):
        return f'{self.reference} - {self.nom}'

    @property
    def cout_mp(self):
        lignes = self.fichetechniqueligne_set.all()
        return sum((float(ligne.quantite) * float(ligne.matiere.cout_unitaire)) for ligne in lignes)

    def cout_mod(self, mod_obj=None):
        if not self.temps_mod_heures:
            return 0
        if mod_obj is None:
            mod_obj = MainOeuvre.objects.first()
        if mod_obj:
            return float(self.temps_mod_heures) * float(mod_obj.taux_horaire)
        return 0

    def cout_variable_unitaire(self, mod_obj=None):
        base_mp = float(self.cout_mp)
        base_mod = float(self.cout_mod(mod_obj))
        base_indirects = float(self.frais_variables_indirects)
        return base_mp + base_mod + base_indirects


class FicheTechniqueLigne(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    matiere = models.ForeignKey(MatierePremiere, on_delete=models.CASCADE)
    quantite = models.DecimalField(max_digits=12, decimal_places=4)

    def __str__(self):
        return f'{self.produit} : {self.quantite} {self.matiere.unite} de {self.matiere.reference}'


class CommandeClient(models.Model):
    STATUT_CHOICES = [
        ('brouillon', 'Brouillon'),
        ('confirme', 'Confirmé'),
        ('annule', 'Annulé'),
        ('termine', 'Terminé'),
    ]

    numero = models.CharField(max_length=30, unique=True, blank=True)
    client = models.CharField(max_length=240)
    date_commande = models.DateField(default=timezone.now)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default='brouillon')
    charges_fixes = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        ordering = ['-date_commande']

    def save(self, *args, **kwargs):
        if not self.numero:
            last = CommandeClient.objects.order_by('-id').first()
            next_id = (last.id + 1) if last else 1
            self.numero = f'CMD-{timezone.now().year}-{next_id:04d}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.numero} - {self.client}'

    @property
    def lignes(self):
        return self.commandeligne_set.all()

    @property
    def quantite_totale(self):
        return sum(float(l.quantite) for l in self.lignes)

    @property
    def ca(self):
        return sum(float(l.ca) for l in self.lignes)

    @property
    def cv(self):
        cv_lignes = sum(float(l.cv) for l in self.lignes)
        charges_var = ChargeIndirecte.objects.filter(nature='variable').aggregate(total=models.Sum('montant'))['total'] or 0
        return float(cv_lignes) + float(charges_var)

    @property
    def cf_total(self):
        charges_fix = ChargeIndirecte.objects.filter(nature='fixe').aggregate(total=models.Sum('montant'))['total'] or 0
        return float(self.charges_fixes) + float(charges_fix)

    @property
    def mscv(self):
        return float(self.ca) - float(self.cv)

    @property
    def resultat_net(self):
        return float(self.mscv) - float(self.cf_total)

    @property
    def taux_mscv(self):
        return (self.mscv / self.ca * 100) if self.ca else 0

    @property
    def seuil_rentabilite_da(self):
        return (self.cf_total / (self.taux_mscv / 100)) if self.taux_mscv else 0

    @property
    def seuil_rentabilite_unites(self):
        mcu = self.ca / self.quantite_totale if self.quantite_totale else 0
        cvu = self.cv / self.quantite_totale if self.quantite_totale else 0
        mscv_unit = float(mcu) - float(cvu)
        return (self.cf_total / mscv_unit) if mscv_unit else 0

    @property
    def point_mort_jours(self):
        ca_annuel = self.ca * 12
        return (float(self.seuil_rentabilite_da) / float(ca_annuel) * 360) if ca_annuel else 0

    @property
    def marge_securite(self):
        return float(self.ca) - float(self.seuil_rentabilite_da)

    @property
    def indice_securite(self):
        return (self.marge_securite / float(self.ca) * 100) if self.ca else 0

    @property
    def levier_operationnel(self):
        if self.resultat_net == 0:
            return 0
        return float(self.mscv) / float(self.resultat_net)


class CommandeLigne(models.Model):
    commande = models.ForeignKey(CommandeClient, on_delete=models.CASCADE)
    produit = models.ForeignKey(Produit, on_delete=models.PROTECT)
    quantite = models.DecimalField(max_digits=12, decimal_places=2, default=1)
    prix_vente_unitaire = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f'{self.commande.numero} - {self.produit.reference} x{self.quantite}'

    @property
    def ca(self):
        return float(self.prix_vente_unitaire) * float(self.quantite)

    @property
    def cout_variable_par_unite(self):
        charges_var = ChargeIndirecte.objects.filter(nature='variable').aggregate(total=models.Sum('montant'))['total'] or 0
        per_unit_indirecte = float(charges_var) / float(self.commande.quantite_totale) if self.commande.quantite_totale else 0
        return float(self.produit.cout_variable_unitaire()) + per_unit_indirecte

    @property
    def cv(self):
        return self.cout_variable_par_unite * float(self.quantite)

    @property
    def mscv(self):
        return float(self.ca) - float(self.cv)
