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
    def est_rentable(self):
        return self.resultat_net > 0

    @property
    def badge_statut(self):
        return 'success' if self.est_rentable else 'danger'

    # ── Données JSON pour les graphiques ────────────────────────────────────

    def get_chart_data(self):
        """Données pour le graphique de rentabilité (points de 0 à quantite*1.5)."""
        q_max = float(self.quantite) * 1.5
        step  = q_max / 20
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