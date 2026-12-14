# Mouhamadou Bamba Dieng
from django.shortcuts import render
from django.views.decorators.http import require_safe


def custom_404_view(request, exception):
    return render(request, '404.html', status=404)


# GET/HEAD seulement : le formulaire de contact a été retiré de la page, mais l'ancienne
# branche POST enregistrait encore des messages sans limite (robots, remplissage du disque).
@require_safe
def home(request):
    return render(request, 'home.html')


@require_safe
def curriculum_vitae(request):
    return render(request, 'curriculum_vitae.html')
