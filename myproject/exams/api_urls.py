from django.urls import path
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from .models import Exam, Question

@csrf_exempt
def ping(request):
    return JsonResponse({"status": "ok"})

@csrf_exempt
def login_api(request):
    if request.method != 'POST':
        return JsonResponse({"detail": "Method not allowed"}, status=405)
    try:
        import json
        try:
            payload = json.loads(request.body.decode('utf-8')) if request.body else {}
        except Exception:
            # Fallback to form-encoded
            payload = request.POST
        username = payload.get('username') or ''
        email = payload.get('email') or ''
        password = payload.get('password') or ''
        # If username missing but email provided, resolve username via email
        if not username and email:
            try:
                user_obj = User.objects.get(email=email)
                username = user_obj.username
            except User.DoesNotExist:
                pass
        if not username or not password:
            return JsonResponse({"detail": "username or email and password required"}, status=400)
        # Try direct lookup by username, else by email
        # Debug logging to trace credentials resolution
        try:
            print(f"[LOGIN_API] payload={payload}")
        except Exception:
            pass

        user_obj = None
        if username:
            # Case-insensitive username match
            user_obj = User.objects.filter(username__iexact=username).first()
        if not user_obj and email:
            user_obj = User.objects.filter(email__iexact=email).first()
        if not user_obj:
            return JsonResponse({"detail": "User not found"}, status=404)
        # Verify password directly
        if not user_obj.check_password(password):
            try:
                print(f"[LOGIN_API] password mismatch for user={user_obj.username}")
            except Exception:
                pass
            return JsonResponse({"detail": "Invalid credentials"}, status=401)
        if not user_obj.is_active:
            return JsonResponse({"detail": "User inactive"}, status=403)
        # Issue JWT tokens for the client
        refresh = RefreshToken.for_user(user_obj)
        return JsonResponse({
            "status": "ok",
            "user": {"username": user_obj.username, "id": user_obj.id},
            "access": str(refresh.access_token),
            "refresh": str(refresh)
        })
    except Exception as e:
        return JsonResponse({"detail": str(e)}, status=500)

urlpatterns = [
    path('ping/', ping, name='api_ping'),
    path('auth/login/', login_api, name='api_login'),
]

# Exams listing endpoints
@csrf_exempt
def exams_list(request):
    if request.method != 'GET':
        return JsonResponse({"detail": "Method not allowed"}, status=405)
    exams = Exam.objects.all().order_by('-created_at')
    data = []
    for e in exams:
        data.append({
            'id': e.id,
            'exam_name': e.exam_name,
            'set_name': e.set_name,
            'number_of_questions': e.number_of_questions,
            'exam_date': e.exam_date.isoformat() if e.exam_date else None,
            'duration': e.duration,
            'is_verified': e.is_verified,
            'created_at': e.created_at.isoformat() if e.created_at else None,
        })
    return JsonResponse(data, safe=False)

@csrf_exempt
def exams_verified(request):
    if request.method != 'GET':
        return JsonResponse({"detail": "Method not allowed"}, status=405)
    exams = Exam.objects.filter(is_verified=True).order_by('-created_at')
    data = []
    for e in exams:
        data.append({
            'id': e.id,
            'exam_name': e.exam_name,
            'set_name': e.set_name,
            'number_of_questions': e.number_of_questions,
            'exam_date': e.exam_date.isoformat() if e.exam_date else None,
            'duration': e.duration,
            'is_verified': e.is_verified,
            'created_at': e.created_at.isoformat() if e.created_at else None,
        })
    return JsonResponse(data, safe=False)

urlpatterns += [
    path('exams/', exams_list, name='api_exams_list'),
    path('exams/verified/', exams_verified, name='api_exams_verified'),
]

@csrf_exempt
def questions_list(request):
    if request.method != 'GET':
        return JsonResponse({"detail": "Method not allowed"}, status=405)
    from django.db.models import Q
    exam_id = request.GET.get('exam_id')
    qs = Question.objects.filter(Q(status='approved') | Q(is_verified=True))
    if exam_id:
        qs = qs.filter(exam_id=exam_id)
    data = []
    for q in qs.order_by('section', 'id'):
        data.append({
            'id': q.id,
            'exam_id': q.exam_id,
            'section': q.section,
            'question_text': q.question_text,
            'options': [q.option1, q.option2, q.option3, q.option4],
            'correct_option': q.correct_option,
            'correct_options': q.correct_options,
        })
    return JsonResponse(data, safe=False)

urlpatterns += [
    path('questions/', questions_list, name='api_questions_list'),
]

# Common alternate paths to match various client expectations
@csrf_exempt
def questions_prefetch(request):
    # Alias to questions_list; some clients call /questions/prefetch
    return questions_list(request)

@csrf_exempt
def exam_questions(request, exam_id: int):
    # Alias for /exams/<id>/questions
    request.GET = request.GET.copy()
    request.GET['exam_id'] = str(exam_id)
    return questions_list(request)

urlpatterns += [
    path('questions/prefetch/', questions_prefetch, name='api_questions_prefetch'),
    path('exams/<int:exam_id>/questions/', exam_questions, name='api_exam_questions'),
]

@csrf_exempt
def submit_exam_api(request, exam_id=None):
    if request.method != 'POST':
        return JsonResponse({"detail": "Method not allowed"}, status=405)
    try:
        import json
        try:
            data = json.loads(request.body.decode('utf-8')) if request.body else {}
        except Exception as e:
            return JsonResponse({"status": "error", "message": f"Invalid JSON: {str(e)}"}, status=400)

        answers = data.get('answers', {})
        review = data.get('review', [])
        # Use exam_id from URL path if provided, otherwise from request body
        if exam_id is None:
            exam_id = data.get('exam_id')
        if not exam_id:
            return JsonResponse({"status": "error", "message": "Missing 'exam_id'"}, status=400)

        # Fetch relevant questions
        from django.db.models import Q
        questions = Question.objects.filter(Q(status='approved') | Q(is_verified=True), exam_id=exam_id).order_by('section', 'id')

        # Resolve user if available, otherwise proceed with a fallback identifier
        from django.contrib.auth.models import User as DjangoUser
        username = data.get('username')
        user_obj = None
        if hasattr(request, 'user') and getattr(request.user, 'is_authenticated', False):
            user_obj = request.user
        elif username:
            user_obj = DjangoUser.objects.filter(username__iexact=username).first()

        option_mapping = {'A': 1, 'B': 2, 'C': 3, 'D': 4}
        response_data = {
            "user": (user_obj.username if user_obj else "unknown_user"),
            "exam_id": exam_id,
            "submitted_at": __import__('datetime').datetime.now().isoformat(),
            "questions": []
        }

        for q in questions:
            qid = str(q.id)
            selected_option = answers.get(qid)
            numeric_option = None
            if selected_option:
                if isinstance(selected_option, str) and selected_option.upper() in option_mapping:
                    numeric_option = option_mapping[selected_option.upper()]
                elif isinstance(selected_option, (int, str)) and str(selected_option).isdigit():
                    numeric_option = int(selected_option)

            # Create UserResponse only if we have a real user
            if user_obj:
                from .models import UserResponse
                ur = UserResponse(
                    user=user_obj,
                    question=q,
                    selected_option=numeric_option,
                    selected_options=str(selected_option) if selected_option else ""
                )
                ur.save()

            response_data["questions"].append({
                "question_id": q.id,
                "section": q.section,
                "question_text": q.question_text,
                "options": [q.option1, q.option2, q.option3, q.option4],
                "selected_option": selected_option,
                "correct_option": getattr(q, 'correct_option', None),
                "correct_options": getattr(q, 'correct_options', None),
                "is_reviewed": qid in review,
                "is_answered": selected_option is not None
            })

        # Persist JSON file (fallback to unknown_user path if no user)
        try:
            import os, json as jsonlib
            if user_obj:
                from .models import user_response_file_path
                file_path = user_response_file_path(instance=user_obj, filename="response.json")
            else:
                # Build a path similar to user_response_file_path but with unknown_user
                timestamp = __import__('datetime').datetime.now().strftime('%Y%m%d%H%M%S')
                file_path = f"user_responses/unknown_user_{timestamp}.json"
            directory = os.path.dirname(file_path)
            if not os.path.exists(directory):
                os.makedirs(directory)
            with open(file_path, "w") as jf:
                jsonlib.dump(response_data, jf, indent=4)
        except Exception:
            pass

        return JsonResponse({"status": "success"})
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=500)

urlpatterns += [
    path('submit/', submit_exam_api, name='api_submit_exam'),
    path('exams/<int:exam_id>/submit/', submit_exam_api, name='api_exam_submit'),
]
