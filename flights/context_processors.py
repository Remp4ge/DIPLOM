
def language_processor(request):
    """Контекстный процессор для передачи языка в шаблоны"""
    return {
        'current_lang': request.session.get('lang', 'ru')
    }