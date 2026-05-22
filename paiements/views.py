from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Etudiant, Paiement
from .forms import EtudiantForm, PaiementForm
from datetime import datetime
from decimal import Decimal
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import json
from functools import wraps
def admin_requis(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        print(f"=== admin_requis appele pour {request.user.username} ===")
        try:
            from paiements.models import Profil
            profil = Profil.objects.get(utilisateur=request.user)
            print(f"ROLE TROUVE: {profil.role}")
            if profil.role == 'admin':
                return view_func(request, *args, **kwargs)
            else:
                print(f"ROLE INSUFFISANT: {profil.role}")
        except Exception as e:
            print(f"ERREUR: {type(e).__name__}: {e}")
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden("Acces refuse. Role administrateur requis.")
    return wrapper

def get_role(user):
    try:
        return user.profil.role
    except:
        return None

@login_required
def accueil(request):
    return render(request, 'paiements/accueil.html')

# ---------- Étudiants ----------
@login_required
def liste_etudiants(request):
    recherche = request.GET.get('q', '')
    if recherche:
        etudiants = Etudiant.objects.filter(
            nom__icontains=recherche
        ) | Etudiant.objects.filter(
            email__icontains=recherche
        )
    else:
        etudiants = Etudiant.objects.all().order_by('id')
    return render(request, 'paiements/liste_etudiants.html', {
        'etudiants': etudiants,
        'recherche': recherche,
    })
@login_required
def ajouter_etudiant(request):
    if request.method == 'POST':
        form = EtudiantForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('liste_etudiants')
    else:
        form = EtudiantForm()
    return render(request, 'paiements/form_etudiant.html', {'form': form})
@login_required
def details_etudiant(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)
    paiements = etudiant.paiements.all().order_by('-date_paiement')
    annee_inscription = etudiant.date_inscription.year
    annees = max(1, datetime.now().year - annee_inscription + 1)
    total_du = Decimal(str(5000.0 * annees))
    total_paye = sum(p.montant for p in paiements) or Decimal('0')
    solde = total_du - total_paye
    return render(request, 'paiements/details_etudiant.html', {
        'etudiant': etudiant,
        'paiements': paiements,
        'total_du': total_du,
        'total_paye': total_paye,
        'solde': solde,
    })

# ---------- Paiements ----------
@login_required
def ajouter_paiement(request):
    if request.method == 'POST':
        form = PaiementForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('liste_etudiants')
    else:
        form = PaiementForm()
    return render(request, 'paiements/form_paiement.html', {'form': form})

# ---------- Impayés ----------

@login_required
def liste_impayes(request):
    impayes = []
    for etudiant in Etudiant.objects.all():
        annee_inscription = etudiant.date_inscription.year
        annees = max(1, datetime.now().year - annee_inscription + 1)
        total_du = Decimal(str(5000.0 * annees))
        total_paye = sum(p.montant for p in etudiant.paiements.all()) or Decimal('0')
        solde = total_du - total_paye
        if solde > 0:
            impayes.append((etudiant, solde, total_du, total_paye))
    return render(request, 'paiements/liste_impayes.html', {'impayes': impayes})

# ---------- Reçu (fichier texte téléchargeable) ----------
@login_required
def generer_recu(request, paiement_id):
    paiement = get_object_or_404(Paiement, pk=paiement_id)
    etudiant = paiement.etudiant

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    p.setFont("Helvetica-Bold", 16)
    p.drawCentredString(width/2, height - 80, "RECU DE PAIEMENT")

    p.setFont("Helvetica", 12)
    p.drawString(80, height - 140, f"ID Paiement  : {paiement.id}")
    p.drawString(80, height - 165, f"Etudiant     : {etudiant.nom}")
    p.drawString(80, height - 190, f"Email        : {etudiant.email}")
    p.drawString(80, height - 215, f"Montant      : {paiement.montant} EUR")
    p.drawString(80, height - 240, f"Date         : {paiement.date_paiement}")
    p.drawString(80, height - 265, f"Mode         : {paiement.get_mode_paiement_display()}")
    p.drawString(80, height - 290, f"Reference    : {paiement.reference if paiement.reference else 'N/A'}")

    p.setFont("Helvetica-Oblique", 11)
    p.drawCentredString(width/2, height - 350, "Merci pour votre paiement.")

    p.showPage()
    p.save()

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="recu_{paiement.id}_{etudiant.nom}.pdf"'
    return response

# ---------- Rappel (fichier texte téléchargeable) ----------
@login_required
def generer_rappel(request, etudiant_id, solde):
    etudiant = get_object_or_404(Etudiant, pk=etudiant_id)
    solde = float(solde)

    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    p.setFont("Helvetica-Bold", 16)
    p.drawCentredString(width/2, height - 80, "RAPPEL DE PAIEMENT")

    p.setFont("Helvetica", 12)
    p.drawString(80, height - 140, f"A : {etudiant.nom}")
    p.drawString(80, height - 165, f"Email : {etudiant.email}")
    p.drawString(80, height - 210, f"Solde impaye : {solde:.2f} EUR")
    p.drawString(80, height - 255, "Merci de regulariser votre situation.")
    p.drawString(80, height - 280, "Cordialement, Service de Scolarite")

    p.showPage()
    p.save()

    buffer.seek(0)
    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="rappel_{etudiant.nom}.pdf"'
    return response
@login_required
def modifier_etudiant(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)
    if request.method == 'POST':
        form = EtudiantForm(request.POST, instance=etudiant)
        if form.is_valid():
            form.save()
            return redirect('liste_etudiants')
    else:
        form = EtudiantForm(instance=etudiant)
    return render(request, 'paiements/form_etudiant.html', {'form': form})
@login_required
@admin_requis
def supprimer_etudiant(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)
    if request.method == 'POST':
        etudiant.delete()
        return redirect('liste_etudiants')
    return render(request, 'paiements/confirmer_suppression.html', {'objet': etudiant})
@login_required
@admin_requis
def modifier_paiement(request, pk):
    paiement = get_object_or_404(Paiement, pk=pk)
    if request.method == 'POST':
        form = PaiementForm(request.POST, instance=paiement)
        if form.is_valid():
            form.save()
            return redirect('details_etudiant', pk=paiement.etudiant.pk)
    else:
        form = PaiementForm(instance=paiement)
    return render(request, 'paiements/form_paiement.html', {'form': form})
@login_required
def supprimer_paiement(request, pk):
    paiement = get_object_or_404(Paiement, pk=pk)
    etudiant_pk = paiement.etudiant.pk
    if request.method == 'POST':
        paiement.delete()
        return redirect('details_etudiant', pk=etudiant_pk)
    return render(request, 'paiements/confirmer_suppression.html', {'objet': paiement})

@login_required
def dashboard(request):
    from decimal import Decimal
    etudiants = Etudiant.objects.all()
    total_etudiants = etudiants.count()
    total_paiements = Paiement.objects.count()

    total_encaisse = sum(p.montant for p in Paiement.objects.all()) or Decimal('0')

    impayes_count = 0
    total_impaye = Decimal('0')
    for etudiant in etudiants:
        annees = max(1, datetime.now().year - etudiant.date_inscription.year + 1)
        total_du = Decimal(str(5000.0 * annees))
        total_paye = sum(p.montant for p in etudiant.paiements.all()) or Decimal('0')
        solde = total_du - total_paye
        if solde > 0:
            impayes_count += 1
            total_impaye += solde

    # Données pour graphique par mode de paiement
    modes = {}
    for p in Paiement.objects.all():
        mode = p.get_mode_paiement_display()
        modes[mode] = modes.get(mode, 0) + 1

    # Données pour graphique mensuel
    from collections import defaultdict
    paiements_par_mois = defaultdict(float)
    for p in Paiement.objects.all():
        cle = f"{p.date_paiement.year}-{p.date_paiement.month:02d}"
        paiements_par_mois[cle] += float(p.montant)
    paiements_par_mois = dict(sorted(paiements_par_mois.items()))

    return render(request, 'paiements/dashboard.html', {
        'total_etudiants': total_etudiants,
        'total_paiements': total_paiements,
        'total_encaisse': total_encaisse,
        'impayes_count': impayes_count,
        'total_impaye': total_impaye,
        'modes_labels': json.dumps(list(modes.keys())),
        'modes_data': json.dumps(list(modes.values())),
        'mois_labels': json.dumps(list(paiements_par_mois.keys())),
        'mois_data': json.dumps(list(paiements_par_mois.values())),
    })
@login_required
def export_etudiants_excel(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Etudiants"

    # En-têtes
    headers = ['ID', 'Nom', 'Email', 'Date inscription', 'Total du', 'Total paye', 'Solde']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0d6efd")
        cell.alignment = Alignment(horizontal="center")

    # Données
    for row, etudiant in enumerate(Etudiant.objects.all(), 2):
        annees = max(1, datetime.now().year - etudiant.date_inscription.year + 1)
        total_du = Decimal(str(5000.0 * annees))
        total_paye = sum(p.montant for p in etudiant.paiements.all()) or Decimal('0')
        solde = total_du - total_paye
        ws.append([etudiant.id, etudiant.nom, etudiant.email,
                   str(etudiant.date_inscription), float(total_du),
                   float(total_paye), float(solde)])

    # Largeur colonnes
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 20

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="etudiants.xlsx"'
    wb.save(response)
    return response


@login_required
def export_paiements_excel(request):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Paiements"

    headers = ['ID', 'Etudiant', 'Montant', 'Date', 'Mode', 'Reference']
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="198754")
        cell.alignment = Alignment(horizontal="center")

    for row, p in enumerate(Paiement.objects.all().order_by('-date_paiement'), 2):
        ws.append([p.id, p.etudiant.nom, float(p.montant),
                   str(p.date_paiement), p.get_mode_paiement_display(),
                   p.reference or 'N/A'])

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 20

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="paiements.xlsx"'
    wb.save(response)
    return response

@login_required
@admin_requis
def gestion_utilisateurs(request):
    from .models import Profil
    utilisateurs = User.objects.all()
    profils = {p.utilisateur_id: p for p in Profil.objects.all()}
    return render(request, 'paiements/gestion_utilisateurs.html', {
        'utilisateurs': utilisateurs,
        'profils': profils,
    })

@login_required
@admin_requis
def changer_role(request, user_id):
    from .models import Profil
    user = get_object_or_404(User, pk=user_id)
    profil, _ = Profil.objects.get_or_create(utilisateur=user)
    if request.method == 'POST':
        nouveau_role = request.POST.get('role')
        if nouveau_role in ['admin', 'comptable']:
            profil.role = nouveau_role
            profil.save()
    return redirect('gestion_utilisateurs')
### 5. Formulaires (`paiements/forms.py`)
# def admin_requis(view_func):
#     @wraps(view_func)
#     def wrapper(request, *args, **kwargs):
#         try:
#             role = request.user.profil.role
#             print(f"USER: {request.user.username}, ROLE: {role}")
#             if role == 'admin':
#                 return view_func(request, *args, **kwargs)
#             else:
#                 print(f"ROLE INSUFFISANT: {role}")
#         except Exception as e:
#             print(f"ERREUR PROFIL: {type(e).__name__}: {e}")
#         from django.http import HttpResponseForbidden
#         return HttpResponseForbidden("Acces refuse. Role administrateur requis.")
#     return wrapper


from django import forms
from .models import Etudiant, Paiement

class EtudiantForm(forms.ModelForm):
    class Meta:
        model = Etudiant
        fields = ['nom', 'email']

class PaiementForm(forms.ModelForm):
    class Meta:
        model = Paiement
        fields = ['etudiant', 'montant', 'mode_paiement', 'reference']
        labels = {
            'mode_paiement': 'Mode de paiement',
        }