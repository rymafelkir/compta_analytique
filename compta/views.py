import json
import csv
from decimal import Decimal

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.http import JsonResponse, HttpResponse
from .models import Devis
from .forms import DevisForm


# ── Dashboard ────────────────────────────────────────────────────────────────

def dashboard(request):
    devis_list = Devis.objects.all()
    total      = devis_list.count()
    rentables  = sum(1 for d in devis_list if d.est_rentable)
    ca_total   = sum(float(d.ca) for d in devis_list)
    rn_total   = sum(float(d.resultat_net) for d in devis_list)

    # 5 derniers devis
    recents = devis_list[:5]

    # Données pour graphique barre global (top 6 devis par CA)
    top_devis = sorted(devis_list, key=lambda d: float(d.ca), reverse=True)[:6]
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
    # Filtre rentabilité côté Python (car c'est une @property)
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
    devis = get_object_or_404(Devis, pk=pk)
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
    """Recalcule les métriques avec un nouveau prix unitaire (AJAX GET)."""
    devis = get_object_or_404(Devis, pk=pk)
    try:
        nouveau_prix = Decimal(request.GET.get('prix', devis.prix_unitaire))
        nouvelle_qte = Decimal(request.GET.get('quantite', devis.quantite))
    except Exception:
        return JsonResponse({'error': 'Paramètre invalide'}, status=400)

    # Calculs temporaires sans sauvegarder
    ca   = nouveau_prix * nouvelle_qte
    cv   = devis.cout_variable_unit * nouvelle_qte
    mscv = ca - cv
    tmscv = float(mscv / ca * 100) if ca else 0
    rn   = mscv - devis.charges_fixes
    sr_da   = float(devis.charges_fixes) / (tmscv / 100) if tmscv else 0
    sr_unit = float(devis.charges_fixes) / float(nouveau_prix - devis.cout_variable_unit) if (nouveau_prix - devis.cout_variable_unit) else 0
    pm   = (sr_da / float(ca) * 360) if ca else 0
    ms   = float(ca) - sr_da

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
        'rentable': float(rn) > 0,
    })

# ── Export CSV ────────────────────────────────────────────────────────────────

def export_csv(request):
    """Exporte tous les devis en CSV."""
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="devis_analytique.csv"'
    response.write('\ufeff')  # BOM pour Excel

    writer = csv.writer(response, delimiter=';')
    writer.writerow([
        'N° Devis', 'Client', 'Produit', 'Statut', 'Date',
        'Quantité', 'Prix Unitaire', 'CVU', 'Charges Fixes',
        'CA', 'CV Total', 'MSCV', 'Taux MSCV %',
        'Résultat Net', 'SR (DA)', 'SR (Unités)', 'Point Mort (j)',
        'Marge Sécurité', 'Indice Sécurité %', 'Rentable'
    ])
    for d in Devis.objects.all():
        writer.writerow([
            d.numero, d.client, d.produit, d.get_statut_display(),
            d.date_creation.strftime('%d/%m/%Y'),
            d.quantite, d.prix_unitaire, d.cout_variable_unit, d.charges_fixes,
            round(float(d.ca), 2), round(float(d.cout_variable_total), 2),
            round(float(d.mscv), 2), round(float(d.taux_mscv), 2),
            round(float(d.resultat_net), 2), round(float(d.seuil_rentabilite_da), 2),
            round(float(d.seuil_rentabilite_unites), 2), round(float(d.point_mort_jours), 1),
            round(float(d.marge_securite), 2), round(float(d.indice_securite), 2),
            'Oui' if d.est_rentable else 'Non',
        ])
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


# ── Analyse comparative ───────────────────────────────────────────────────────

def analyse(request):
    all_devis = list(Devis.objects.all())
    if not all_devis:
        return render(request, 'compta/analyse.html', {'vide': True})

    total     = len(all_devis)
    rentables = [d for d in all_devis if d.est_rentable]

    ca_total   = sum(float(d.ca) for d in all_devis)
    cv_total   = sum(float(d.cout_variable_total) for d in all_devis)
    cf_total   = sum(float(d.charges_fixes) for d in all_devis)
    mscv_total = sum(float(d.mscv) for d in all_devis)
    rn_total   = sum(float(d.resultat_net) for d in all_devis)
    taux_mscv_moyen = (mscv_total / ca_total * 100) if ca_total else 0

    top_rentables = sorted(all_devis, key=lambda d: float(d.resultat_net), reverse=True)[:5]
    top_risque    = sorted(all_devis, key=lambda d: float(d.indice_securite))[:5]

    sorted_by_date = sorted(all_devis, key=lambda d: d.date_creation.date())
    evo_labels = [d.date_creation.strftime('%d/%m') for d in sorted_by_date]
    evo_ca     = [round(float(d.ca), 2) for d in sorted_by_date]
    evo_rn     = [round(float(d.resultat_net), 2) for d in sorted_by_date]

    # Scatter : TMSCV vs CA
    scatter_data = [
        {'x': round(float(d.ca), 0), 'y': round(float(d.taux_mscv), 1), 'label': d.numero}
        for d in all_devis
    ]

    ctx = {
        'total': total,
        'nb_rentables': len(rentables),
        'nb_perdants': total - len(rentables),
        'taux_succes': round(len(rentables) / total * 100, 1) if total else 0,
        'ca_total': ca_total,
        'cv_total': cv_total,
        'cf_total': cf_total,
        'mscv_total': mscv_total,
        'rn_total': rn_total,
        'taux_mscv_moyen': round(taux_mscv_moyen, 1),
        'top_rentables': top_rentables,
        'top_risque': top_risque,
        'evo_labels': json.dumps(evo_labels),
        'evo_ca': json.dumps(evo_ca),
        'evo_rn': json.dumps(evo_rn),
        'scatter_data': json.dumps(scatter_data),
    }
    return render(request, 'compta/analyse.html', ctx)