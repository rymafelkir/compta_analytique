import json
import csv
import io
from decimal import Decimal
from collections import Counter

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse, HttpResponse

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from .models import (
    Devis, CentreAnalyse, Compte, ChargeIndirecte, MatierePremiere,
    MainOeuvre, Produit, FicheTechniqueLigne, CommandeClient, CommandeLigne,
)
from .forms import (
    DevisForm, ProduitForm, FicheTechniqueLigneForm, CommandeClientForm,
    CommandeLigneForm, MatierePremiereForm, MainOeuvreForm, ChargeIndirecteForm,
    CompteForm, CentreAnalyseForm,
)


# ── Dashboard ────────────────────────────────────────────────────────────────

def dashboard(request):
    devis_list = Devis.objects.all()
    total      = devis_list.count()
    rentables  = sum(1 for d in devis_list if d.est_rentable)
    ca_total   = sum(float(d.ca) for d in devis_list)
    rn_total   = sum(float(d.resultat_net) for d in devis_list)

    recents = devis_list[:5]

    top_devis  = sorted(devis_list, key=lambda d: float(d.ca), reverse=True)[:6]
    bar_labels = [d.numero for d in top_devis]
    bar_ca     = [float(d.ca) for d in top_devis]
    bar_mscv   = [float(d.mscv) for d in top_devis]
    bar_rn     = [float(d.resultat_net) for d in top_devis]

    ctx = {
        'total': total,
        'rentables': rentables,
        'non_rentables': total - rentables,
        'ca_total': ca_total,
        'rn_total': rn_total,
        'recents': recents,
        'bar_labels': json.dumps(bar_labels),
        'bar_ca':     json.dumps(bar_ca),
        'bar_mscv':   json.dumps(bar_mscv),
        'bar_rn':     json.dumps(bar_rn),
    }
    return render(request, 'compta/dashboard.html', ctx)


# ── CRUD Devis ────────────────────────────────────────────────────────────────

def devis_list(request):
    q      = request.GET.get('q', '')
    statut = request.GET.get('statut', '')
    rent   = request.GET.get('rent', '')
    qs     = Devis.objects.all()
    if q:
        qs = qs.filter(Q(client__icontains=q) | Q(produit__icontains=q) | Q(numero__icontains=q))
    if statut:
        qs = qs.filter(statut=statut)
    devis_list_all = list(qs)
    if rent == 'oui':
        devis_list_all = [d for d in devis_list_all if d.est_rentable]
    elif rent == 'non':
        devis_list_all = [d for d in devis_list_all if not d.est_rentable]
    return render(request, 'compta/devis_list.html', {
        'devis_list': devis_list_all, 'q': q, 'statut': statut, 'rent': rent
    })


def devis_create(request):
    form = DevisForm(request.POST or None)
    if form.is_valid():
        devis = form.save()
        messages.success(request, f'✅ Devis {devis.numero} créé avec succès !')
        return redirect('devis_detail', pk=devis.pk)
    return render(request, 'compta/devis_form.html', {'form': form, 'titre': 'Nouveau Devis'})


def devis_detail(request, pk):
    devis      = get_object_or_404(Devis, pk=pk)
    chart_data = devis.get_chart_data()
    radar_data = devis.get_radar_data()
    return render(request, 'compta/devis_detail.html', {
        'devis': devis,
        'chart_json': json.dumps(chart_data),
        'radar_json': json.dumps(radar_data),
    })


def devis_update(request, pk):
    devis = get_object_or_404(Devis, pk=pk)
    form  = DevisForm(request.POST or None, instance=devis)
    if form.is_valid():
        form.save()
        messages.success(request, f'✅ Devis {devis.numero} mis à jour !')
        return redirect('devis_detail', pk=devis.pk)
    return render(request, 'compta/devis_form.html', {'form': form, 'titre': f'Modifier {devis.numero}'})


def devis_delete(request, pk):
    devis = get_object_or_404(Devis, pk=pk)
    if request.method == 'POST':
        num = devis.numero
        devis.delete()
        messages.warning(request, f'🗑️ Devis {num} supprimé.')
        return redirect('devis_list')
    return render(request, 'compta/devis_confirm_delete.html', {'devis': devis})


# ── Simulateur What-If (AJAX) ─────────────────────────────────────────────────

def simulateur(request, pk):
    devis = get_object_or_404(Devis, pk=pk)
    try:
        nouveau_prix = Decimal(request.GET.get('prix', devis.prix_unitaire))
        nouvelle_qte = Decimal(request.GET.get('quantite', devis.quantite))
        nouvelles_cf = Decimal(request.GET.get('charges_fixes', devis.charges_fixes))
    except Exception:
        return JsonResponse({'error': 'Paramètre invalide'}, status=400)

    ca    = nouveau_prix * nouvelle_qte
    cv    = devis.cout_variable_unit * nouvelle_qte
    mscv  = ca - cv
    tmscv = float(mscv / ca * 100) if ca else 0
    rn    = mscv - nouvelles_cf
    sr_da   = float(nouvelles_cf) / (tmscv / 100) if tmscv else 0
    sr_unit = float(nouvelles_cf) / float(nouveau_prix - devis.cout_variable_unit) if (nouveau_prix - devis.cout_variable_unit) else 0
    pm    = (sr_da / float(ca) * 360) if ca else 0
    ms    = float(ca) - sr_da
    is_pct = (ms / float(ca) * 100) if ca else 0
    levier = float(mscv) / float(rn) if rn else 0

    return JsonResponse({
        'ca':      round(float(ca), 2),
        'cv':      round(float(cv), 2),
        'mscv':    round(float(mscv), 2),
        'tmscv':   round(tmscv, 2),
        'rn':      round(float(rn), 2),
        'sr_da':   round(sr_da, 2),
        'sr_unit': round(sr_unit, 2),
        'pm':      round(pm, 1),
        'ms':      round(ms, 2),
        'is':      round(is_pct, 1),
        'levier': round(levier, 2),
        'rentable': float(rn) > 0,
    })


def simulateur_commande(request, pk):
    commande = get_object_or_404(CommandeClient, pk=pk)
    try:
        variation_prix_pct = float(request.GET.get('prix_pct', 0))
        variation_qte_pct = float(request.GET.get('qte_pct', 0))
        variation_cf_pct = float(request.GET.get('cf_pct', 0))
    except Exception:
        return JsonResponse({'error': 'Paramètre invalide'}, status=400)

    # Calculs actuels
    ca_actuel = float(commande.ca)
    cv_actuel = float(commande.cv)
    mscv_actuel = float(commande.mscv)
    rn_actuel = float(commande.resultat_net)
    sr_actuel = float(commande.seuil_rentabilite_da)
    is_actuel = float(commande.indice_securite)
    levier_actuel = float(commande.levier_operationnel)

    # Simulé
    ca_sim = ca_actuel * (1 + variation_prix_pct / 100) * (1 + variation_qte_pct / 100)
    cv_sim = cv_actuel * (1 + variation_qte_pct / 100)
    cf_sim = float(commande.cf_total) * (1 + variation_cf_pct / 100)
    mscv_sim = ca_sim - cv_sim
    rn_sim = mscv_sim - cf_sim
    sr_sim = cf_sim / (mscv_sim / ca_sim) if ca_sim else 0
    ms_sim = ca_sim - sr_sim
    is_sim = (ms_sim / ca_sim * 100) if ca_sim else 0
    levier_sim = mscv_sim / rn_sim if rn_sim else 0

    return JsonResponse({
        'actuel': {
            'ca': round(ca_actuel, 2), 'cv': round(cv_actuel, 2), 'mscv': round(mscv_actuel, 2),
            'rn': round(rn_actuel, 2), 'sr': round(sr_actuel, 2), 'is': round(is_actuel, 1),
            'levier': round(levier_actuel, 2),
        },
        'simule': {
            'ca': round(ca_sim, 2), 'cv': round(cv_sim, 2), 'mscv': round(mscv_sim, 2),
            'rn': round(rn_sim, 2), 'sr': round(sr_sim, 2), 'is': round(is_sim, 1),
            'levier': round(levier_sim, 2),
        },
    })


# ── Plan de Comptes SCF ───────────────────────────────────────────────────────

def comptes_list(request):
    comptes = Compte.objects.all()
    return render(request, 'compta/comptes_list.html', {'comptes': comptes})


def comptes_create(request):
    form = CompteForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, '✅ Compte créé.')
        return redirect('comptes_list')
    return render(request, 'compta/comptes_form.html', {'form': form, 'titre': 'Nouveau Compte'})


def comptes_update(request, pk):
    compte = get_object_or_404(Compte, pk=pk)
    form = CompteForm(request.POST or None, instance=compte)
    if form.is_valid():
        form.save()
        messages.success(request, '✅ Compte mis à jour.')
        return redirect('comptes_list')
    return render(request, 'compta/comptes_form.html', {'form': form, 'titre': f'Modifier {compte}'})


def comptes_delete(request, pk):
    compte = get_object_or_404(Compte, pk=pk)
    if request.method == 'POST':
        compte.delete()
        messages.warning(request, f'🗑️ Compte {compte} supprimé.')
        return redirect('comptes_list')
    return render(request, 'compta/comptes_confirm_delete.html', {'compte': compte})


# ── Produits et Fiche Technique ───────────────────────────────────────────────

def produits_list(request):
    produits = Produit.objects.all()
    return render(request, 'compta/produits_list.html', {'produits': produits})


def produits_detail(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    fiche = produit.fichetechniqueligne_set.all()
    return render(request, 'compta/produits_detail.html', {'produit': produit, 'fiche': fiche})


def produits_create(request):
    form = ProduitForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, '✅ Produit créé.')
        return redirect('produits_list')
    return render(request, 'compta/produits_form.html', {'form': form, 'titre': 'Nouveau Produit'})


def produits_update(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    form = ProduitForm(request.POST or None, instance=produit)
    if form.is_valid():
        form.save()
        messages.success(request, '✅ Produit mis à jour.')
        return redirect('produits_detail', pk=produit.pk)
    return render(request, 'compta/produits_form.html', {'form': form, 'titre': f'Modifier {produit}'})


def produits_delete(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == 'POST':
        produit.delete()
        messages.warning(request, f'🗑️ Produit {produit} supprimé.')
        return redirect('produits_list')
    return render(request, 'compta/produits_confirm_delete.html', {'produit': produit})


# ── Export Excel ──────────────────────────────────────────────────────────────

def export_excel(request):
    """
    Export Excel (.xlsx) avec :
      - Filtres actifs repris depuis les paramètres GET
      - Feuille 1 : liste des devis (vert = rentable, rouge = non rentable)
      - Feuille 2 : Compte de Résultat Différentiel agrégé
    """

    # Filtres
    q      = request.GET.get('q', '')
    statut = request.GET.get('statut', '')
    rent   = request.GET.get('rent', '')

    qs = Devis.objects.all()
    if q:
        qs = qs.filter(Q(client__icontains=q) | Q(produit__icontains=q) | Q(numero__icontains=q))
    if statut:
        qs = qs.filter(statut=statut)

    all_devis = list(qs)
    if rent == 'oui':
        all_devis = [d for d in all_devis if d.est_rentable]
    elif rent == 'non':
        all_devis = [d for d in all_devis if not d.est_rentable]

    # Styles
    VERT_BG  = PatternFill('solid', start_color='C6EFCE')
    ROUGE_BG = PatternFill('solid', start_color='FFC7CE')
    JAUNE_BG = PatternFill('solid', start_color='FFEB9C')
    BLEU_BG  = PatternFill('solid', start_color='BDD7EE')
    GRIS_BG  = PatternFill('solid', start_color='D9D9D9')
    HEADER_BG = PatternFill('solid', start_color='2E75B6')
    TITRE_BG  = PatternFill('solid', start_color='1F4E79')

    NORMAL   = Font(name='Arial', size=10)
    BOLD     = Font(bold=True, name='Arial', size=10)
    BOLD_WHT = Font(bold=True, name='Arial', size=10, color='FFFFFF')
    ITALIC   = Font(italic=True, name='Arial', size=9, color='595959')

    CENTRE = Alignment(horizontal='center', vertical='center')
    DROITE = Alignment(horizontal='right',  vertical='center')
    GAUCHE = Alignment(horizontal='left',   vertical='center')

    thin   = Side(style='thin', color='AAAAAA')
    BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

    FMT_DA  = '#,##0.00 "DA"'
    FMT_PCT = '0.0"%"'

    wb = Workbook()

    # ══ FEUILLE 1 : Liste des devis ══════════════════════════════════════════
    ws = wb.active
    ws.title = 'Devis'

    filtre_txt = []
    if q:      filtre_txt.append(f'Recherche: {q}')
    if statut: filtre_txt.append(f'Statut: {statut}')
    if rent:   filtre_txt.append(f'Rentabilité: {rent}')

    titre_str = 'Export Analytique — Devis'
    if filtre_txt:
        titre_str += '  [' + ' | '.join(filtre_txt) + ']'

    ws.merge_cells('A1:T1')
    ws['A1'] = titre_str
    ws['A1'].font      = Font(bold=True, name='Arial', size=13, color='FFFFFF')
    ws['A1'].fill      = TITRE_BG
    ws['A1'].alignment = CENTRE
    ws.row_dimensions[1].height = 28

    from django.utils import timezone
    ws.merge_cells('A2:T2')
    ws['A2'] = f'{len(all_devis)} devis exportés — {timezone.now().strftime("%d/%m/%Y %H:%M")}'
    ws['A2'].font      = ITALIC
    ws['A2'].alignment = CENTRE

    HEADERS = [
        'N° Devis', 'Client', 'Produit', 'Statut', 'Date',
        'Quantité', 'Prix Unit.', 'CVU', 'Charges Fixes',
        'CA', 'CV Total', 'MSCV', 'Taux MSCV %',
        'Résultat Net', 'SR (DA)', 'SR (Unités)', 'Point Mort (j)',
        'Marge Sécu.', 'Indice Sécu %', 'Rentable',
    ]
    for col, h in enumerate(HEADERS, 1):
        cell = ws.cell(row=3, column=col, value=h)
        cell.font      = BOLD_WHT
        cell.fill      = HEADER_BG
        cell.alignment = CENTRE
        cell.border    = BORDER
    ws.row_dimensions[3].height = 22
    ws.freeze_panes = 'A4'

    formats = [
        None, None, None, None, None,
        '#,##0.00', FMT_DA, FMT_DA, FMT_DA,
        FMT_DA, FMT_DA, FMT_DA, FMT_PCT,
        FMT_DA, FMT_DA, '#,##0.00', '#,##0.0',
        FMT_DA, FMT_PCT, None,
    ]

    for row_i, d in enumerate(all_devis, 4):
        bg = VERT_BG if d.est_rentable else ROUGE_BG
        data = [
            d.numero, d.client, d.produit, d.get_statut_display(),
            d.date_creation.strftime('%d/%m/%Y'),
            float(d.quantite), float(d.prix_unitaire),
            float(d.cout_variable_unit), float(d.charges_fixes),
            float(d.ca), float(d.cout_variable_total),
            float(d.mscv), float(d.taux_mscv),
            float(d.resultat_net), float(d.seuil_rentabilite_da),
            float(d.seuil_rentabilite_unites), float(d.point_mort_jours),
            float(d.marge_securite), float(d.indice_securite),
            'OUI ✅' if d.est_rentable else 'NON ❌',
        ]
        for col_i, (val, fmt) in enumerate(zip(data, formats), 1):
            cell = ws.cell(row=row_i, column=col_i, value=val)
            cell.fill      = bg
            cell.border    = BORDER
            cell.font      = NORMAL
            cell.alignment = GAUCHE if col_i <= 5 else DROITE
            if fmt:
                cell.number_format = fmt

    col_widths = [14,22,22,12,11,10,12,12,14,14,12,12,12,14,14,13,14,13,13,10]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    # ══ FEUILLE 2 : Compte de Résultat Différentiel ══════════════════════════
    ws2 = wb.create_sheet('Résultat Différentiel')

    ca_t   = sum(float(d.ca)                  for d in all_devis) or 0
    cv_t   = sum(float(d.cout_variable_total)  for d in all_devis) or 0
    cf_t   = sum(float(d.charges_fixes)        for d in all_devis) or 0
    mscv_t = ca_t - cv_t
    rn_t   = mscv_t - cf_t
    tmscv  = (mscv_t / ca_t * 100) if ca_t else 0
    sr_da  = (cf_t / (tmscv / 100)) if tmscv else 0
    pm_j   = (sr_da / ca_t * 360)   if ca_t  else 0
    ms     = ca_t - sr_da
    is_pct = (ms / ca_t * 100)      if ca_t  else 0

    ws2.merge_cells('A1:D1')
    ws2['A1'] = 'Compte de Résultat Différentiel — Portefeuille Global'
    ws2['A1'].font      = Font(bold=True, name='Arial', size=13, color='FFFFFF')
    ws2['A1'].fill      = TITRE_BG
    ws2['A1'].alignment = CENTRE
    ws2.row_dimensions[1].height = 28

    ws2.merge_cells('A2:D2')
    sous_titre = f'Basé sur {len(all_devis)} devis'
    if filtre_txt:
        sous_titre += ' — Filtres : ' + ', '.join(filtre_txt)
    ws2['A2'] = sous_titre
    ws2['A2'].font      = ITALIC
    ws2['A2'].alignment = CENTRE

    for col, h in enumerate(['Rubrique', 'Montant (DA)', '% du CA', 'Note'], 1):
        cell = ws2.cell(row=3, column=col, value=h)
        cell.font      = BOLD_WHT
        cell.fill      = HEADER_BG
        cell.alignment = CENTRE
        cell.border    = BORDER
    ws2.row_dimensions[3].height = 20

    CRD_ROWS = [
        ('Chiffre d\'Affaires (CA)',        ca_t,   100.0,                          '= Prix × Quantité',       BLEU_BG,  True,  FMT_DA),
        ('− Coûts Variables (CV)',          cv_t,   (cv_t/ca_t*100) if ca_t else 0, '= CVU × Quantité',        ROUGE_BG, False, FMT_DA),
        ('= Marge / Coût Variable (MSCV)',  mscv_t, tmscv,                          '= CA − CV',               VERT_BG,  True,  FMT_DA),
        ('− Charges Fixes (CF)',            cf_t,   None,                           'Indépendantes du volume', ROUGE_BG, False, FMT_DA),
        ('= Résultat Net (RN)',             rn_t,   None,                           '= MSCV − CF',             VERT_BG if rn_t >= 0 else ROUGE_BG, True, FMT_DA),
        (None, None, None, None, None, False, None),
        ('Seuil de Rentabilité (SR)',       sr_da,  None,  '= CF / Taux MSCV',      JAUNE_BG, False, FMT_DA),
        ('Point Mort',                      pm_j,   None,  'en jours (base 360)',   JAUNE_BG, False, '#,##0.0 "j"'),
        ('Marge de Sécurité',               ms,     None,  '= CA − SR',             BLEU_BG,  False, FMT_DA),
        ('Indice de Sécurité',              is_pct, None,  '= MS / CA × 100',       BLEU_BG,  False, FMT_PCT),
    ]

    for i, row_data in enumerate(CRD_ROWS, 4):
        label, montant, pct, note, bg, bold, fmt_m = row_data
        if label is None:
            ws2.row_dimensions[i].height = 8
            continue
        ws2.row_dimensions[i].height = 22
        fnt = Font(bold=bold, name='Arial', size=10)

        c1 = ws2.cell(row=i, column=1, value=label)
        c1.font = fnt; c1.fill = bg; c1.border = BORDER; c1.alignment = GAUCHE

        c2 = ws2.cell(row=i, column=2, value=abs(montant) if montant is not None else None)
        c2.font = fnt; c2.fill = bg; c2.border = BORDER
        c2.alignment = DROITE
        if fmt_m: c2.number_format = fmt_m

        c3 = ws2.cell(row=i, column=3, value=round(pct, 1) if pct is not None else '—')
        c3.font = fnt; c3.fill = bg; c3.border = BORDER; c3.alignment = CENTRE
        if pct is not None: c3.number_format = FMT_PCT

        c4 = ws2.cell(row=i, column=4, value=note)
        c4.font = ITALIC; c4.fill = bg; c4.border = BORDER; c4.alignment = GAUCHE

    for col, w in zip('ABCD', [38, 18, 12, 32]):
        ws2.column_dimensions[col].width = w

    # Réponse HTTP
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    fname = 'devis_analytique' + ('_filtre' if filtre_txt else '') + '.xlsx'
    response = HttpResponse(
        buf.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{fname}"'
    return response


# ── Duplication ───────────────────────────────────────────────────────────────

def devis_dupliquer(request, pk):
    original = get_object_or_404(Devis, pk=pk)
    nouveau  = Devis(
        client=f'{original.client} (copie)',
        produit=original.produit,
        description=original.description,
        statut='brouillon',
        quantite=original.quantite,
        prix_unitaire=original.prix_unitaire,
        cout_variable_unit=original.cout_variable_unit,
        charges_fixes=original.charges_fixes,
    )
    nouveau.save()
    messages.success(request, f'📋 Devis dupliqué → {nouveau.numero}')
    return redirect('devis_update', pk=nouveau.pk)


# ── Commandes clients (module 1/2) ───────────────────────────────────────────

def commande_list(request):
    commandes = CommandeClient.objects.order_by('-date_commande').all()
    return render(request, 'compta/commande_list.html', {'commandes': commandes})


def commande_detail(request, pk):
    commande = get_object_or_404(CommandeClient, pk=pk)
    return render(request, 'compta/commande_detail.html', {
        'commande': commande,
        'lignes': commande.lignes,
    })


def commande_create(request):
    form = CommandeClientForm(request.POST or None)
    if form.is_valid():
        commande = form.save()
        messages.success(request, f'✅ Commande {commande.numero} créée.')
        return redirect('commande_detail', pk=commande.pk)
    return render(request, 'compta/commande_form.html', {'form': form, 'titre': 'Nouvelle Commande'})


def commande_update(request, pk):
    commande = get_object_or_404(CommandeClient, pk=pk)
    form = CommandeClientForm(request.POST or None, instance=commande)
    if form.is_valid():
        form.save()
        messages.success(request, f'✅ Commande {commande.numero} mise à jour.')
        return redirect('commande_detail', pk=commande.pk)
    return render(request, 'compta/commande_form.html', {'form': form, 'titre': f'Modifier {commande.numero}'})


def commande_delete(request, pk):
    commande = get_object_or_404(CommandeClient, pk=pk)
    if request.method == 'POST':
        numero = commande.numero
        commande.delete()
        messages.warning(request, f'🗑️ Commande {numero} supprimée.')
        return redirect('commande_list')
    return render(request, 'compta/commande_confirm_delete.html', {'commande': commande})


# ── Analyse comparative ───────────────────────────────────────────────────────

def analyse(request):
    all_devis = list(Devis.objects.all())
    if not all_devis:
        return render(request, 'compta/analyse.html', {'vide': True})

    total     = len(all_devis)
    rentables = [d for d in all_devis if d.est_rentable]

    ca_total   = sum(float(d.ca)                  for d in all_devis)
    cv_total   = sum(float(d.cout_variable_total)  for d in all_devis)
    cf_total   = sum(float(d.charges_fixes)        for d in all_devis)
    mscv_total = sum(float(d.mscv)                for d in all_devis)
    rn_total   = sum(float(d.resultat_net)         for d in all_devis)

    taux_mscv_moyen = (mscv_total / ca_total * 100) if ca_total else 0

    sr_global_da    = (cf_total / (taux_mscv_moyen / 100)) if taux_mscv_moyen else 0
    pm_global_jours = (sr_global_da / ca_total * 360)       if ca_total        else 0
    ms_global       = ca_total - sr_global_da
    is_global       = (ms_global / ca_total * 100)          if ca_total        else 0

    crd = {
        'ca':    round(ca_total, 2),
        'cv':    round(cv_total, 2),
        'mscv':  round(mscv_total, 2),
        'tmscv': round(taux_mscv_moyen, 1),
        'cf':    round(cf_total, 2),
        'rn':    round(rn_total, 2),
        'sr_da': round(sr_global_da, 2),
        'pm_j':  round(pm_global_jours, 1),
        'ms':    round(ms_global, 2),
        'is':    round(is_global, 1),
    }

    top_rentables  = sorted(all_devis, key=lambda d: float(d.resultat_net),  reverse=True)[:5]
    top_risque     = sorted(all_devis, key=lambda d: float(d.indice_securite))[:5]
    top_taux_mscv  = sorted(all_devis, key=lambda d: float(d.taux_mscv),     reverse=True)[:5]

    sorted_by_date = sorted(all_devis, key=lambda d: d.date_creation.date())
    evo_labels = [d.date_creation.strftime('%d/%m') for d in sorted_by_date]
    evo_ca     = [round(float(d.ca), 2)            for d in sorted_by_date]
    evo_rn     = [round(float(d.resultat_net), 2)  for d in sorted_by_date]
    evo_mscv   = [round(float(d.mscv), 2)          for d in sorted_by_date]

    scatter_data = [
        {
            'x':        round(float(d.ca), 0),
            'y':        round(float(d.taux_mscv), 1),
            'label':    d.numero,
            'rentable': d.est_rentable,
            'rn':       round(float(d.resultat_net), 2),
        }
        for d in all_devis
    ]

    statut_counts = Counter(d.statut for d in all_devis)
    statut_labels = list(statut_counts.keys())
    statut_values = list(statut_counts.values())

    ctx = {
        'total':            total,
        'nb_rentables':     len(rentables),
        'nb_perdants':      total - len(rentables),
        'taux_succes':      round(len(rentables) / total * 100, 1) if total else 0,
        'ca_total':         ca_total,
        'cv_total':         cv_total,
        'cf_total':         cf_total,
        'mscv_total':       mscv_total,
        'rn_total':         rn_total,
        'taux_mscv_moyen':  round(taux_mscv_moyen, 1),
        'crd':              crd,
        'top_rentables':    top_rentables,
        'top_risque':       top_risque,
        'top_taux_mscv':    top_taux_mscv,
        'evo_labels':       json.dumps(evo_labels),
        'evo_ca':           json.dumps(evo_ca),
        'evo_rn':           json.dumps(evo_rn),
        'evo_mscv':         json.dumps(evo_mscv),
        'scatter_data':     json.dumps(scatter_data),
        'statut_labels':    json.dumps(statut_labels),
        'statut_values':    json.dumps(statut_values),
    }
    return render(request, 'compta/analyse.html', ctx)