from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test, login_required
from .models import *
import os
import json
from .forms import QuestionForm, ExamBasicDetailsForm, SetSelectionForm
import datetime
from django.http import JsonResponse
from django.core.serializers.json import DjangoJSONEncoder
from django.views.decorators.csrf import csrf_exempt
from django.core.serializers import serialize
from django.db.models import Q
import random
from django.utils import timezone


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('rules')  # Redirect to the rules page
        else:
            messages.error(request, 'Invalid username or password')
    return render(request, 'login.html')


def rules_view(request):
    # Check if there are any approved questions
    approved_questions = Question.objects.filter(status='approved')
    if not approved_questions.exists():
        messages.warning(request, "No approved questions are available at this time. Please check back later.")
    return render(request, 'rules.html')


@login_required
def set_selection_view(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            exam_name = data.get('exam_name')
            set_name = data.get('set_name')
            num_questions = int(data.get('num_questions'))
            questions_data = data.get('questions', [])

            # Create a new exam
            exam = Exam.objects.create(
                exam_name=exam_name,
                set_name=set_name,
                number_of_questions=num_questions,
                created_by=request.user
            )

            # Create questions
            for question_data in questions_data:
                correct_options = ','.join(str(ord(opt) - ord('A') + 1) for opt in question_data['correctAnswers'])
                Question.objects.create(
                    exam=exam,
                    section=set_name,
                    question_text=question_data['questionText'],
                    option1=question_data['options']['A'],
                    option2=question_data['options']['B'],
                    option3=question_data['options']['C'],
                    option4=question_data['options']['D'],
                    correct_options=correct_options,
                    status='pending'
                )

            return JsonResponse({'status': 'success', 'exam_id': exam.id})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)

    # Fetch all exams created by the current user
    exams = Exam.objects.filter(created_by=request.user)
    return render(request, 'set_selection.html', {
        'exams': exams
    })


def question_entry_view(request, exam_id, question_number):
    exam = Exam.objects.get(id=exam_id)
    total_questions = exam.number_of_questions

    # Initialize session data for storing questions
    if 'questions' not in request.session:
        request.session['questions'] = [{} for _ in range(total_questions)]
    # Ensure the questions list has the correct length
    elif len(request.session['questions']) < total_questions:
        # Extend the list if it's too short
        request.session['questions'].extend([{} for _ in range(total_questions - len(request.session['questions']))])
        request.session.modified = True

    # Get the current question data from the session
    question_data = request.session['questions'][question_number - 1]

    if request.method == 'POST':
        # Save the current question data
        question_data['question'] = request.POST.get('question', '')
        question_data['option1'] = request.POST.get('option1', '')
        question_data['option2'] = request.POST.get('option2', '')
        question_data['option3'] = request.POST.get('option3', '')
        question_data['option4'] = request.POST.get('option4', '')
        
        # Handle multiple correct options
        correct_options = request.POST.getlist('correct_options')
        question_data['correct_options'] = ','.join(correct_options)
        
        # For backward compatibility with single correct_option field
        if correct_options:
            question_data['correct_option'] = correct_options[0]
        
        request.session['questions'][question_number - 1] = question_data
        request.session.modified = True

        # Handle navigation
        if 'next' in request.POST and question_number < total_questions:
            return redirect('question_entry', exam_id=exam_id, question_number=question_number + 1)
        elif 'previous' in request.POST and question_number > 1:
            return redirect('question_entry', exam_id=exam_id, question_number=question_number - 1)
        elif 'submit' in request.POST:
            # Save all questions to the database with pending status
            for question in request.session['questions']:
                Question.objects.create(
                    exam=exam,
                    section=exam.set_name,  # Set section to match set_name
                    question_text=question['question'],
                    option1=question['option1'],
                    option2=question['option2'],
                    option3=question['option3'],
                    option4=question['option4'],
                    correct_option=int(question['correct_option']) if question.get('correct_option') else None,
                    correct_options=question.get('correct_options', ''),
                    status='pending'  # Set default status to pending
                )
            # Clear session data
            del request.session['questions']
            messages.success(request, "Questions submitted for review.")
            return redirect('set_selection')

    return render(request, 'question_entry.html', {
        'exam': exam,
        'question_number': question_number,
        'total_questions': total_questions,
        'question_data': question_data
    })


# Helper function to check if user is a checker
def is_checker(user):
    return user.is_superuser or user.groups.filter(name='Checker').exists()


@user_passes_test(is_checker)
def question_checker_view(request):
    """View for checkers to review and approve/reject questions"""
    
    # Get all pending questions
    pending_questions = Question.objects.filter(status='pending')
    
    # Get exams that have pending questions - fixed query
    exam_ids = pending_questions.values_list('exam_id', flat=True).distinct()
    exams = Exam.objects.filter(id__in=exam_ids)
    
    # If filtering by exam
    exam_id = request.GET.get('exam_id')
    if exam_id:
        pending_questions = pending_questions.filter(exam_id=exam_id)
    
    if request.method == 'POST':
        # Get the approved question IDs from the form submission
        approved_question_ids = request.POST.getlist('approved_questions')
        
        # All questions that were displayed are considered for review
        reviewed_question_ids = request.POST.getlist('question_id')

        # Debug: Print all POST data
        print("POST data:", dict(request.POST))

        for q_id in reviewed_question_ids:
            question = get_object_or_404(Question, id=q_id)
            if q_id in approved_question_ids:
                question.status = 'approved'
                question.rejection_remark = ''  # Clear any previous remark
                question.is_resubmitted = False  # Reset resubmission flag
            else:
                question.status = 'rejected'
                # Save the rejection remark from POST data
                remark = request.POST.get(f'remark_{q_id}', '')
                print(f"Question {q_id} - Remark key: remark_{q_id}, Value: '{remark}'")
                question.rejection_remark = remark
                question.is_resubmitted = False  # Reset resubmission flag if rejected again
            question.checked_by = request.user
            question.checked_date = datetime.datetime.now()
            question.save()
            print(f"Saved question {q_id} - Status: {question.status}, Remark: '{question.rejection_remark}'")
        
        messages.success(request, "Your review has been submitted.")
        return redirect('question_checker')
    
    # Serialize questions to JSON
    questions_json = serialize('json', pending_questions)

    context = {
        'pending_questions': pending_questions,
        'exams': exams,
        'questions_json': questions_json,
        'selected_exam': int(exam_id) if exam_id else None,
    }
    
    return render(request, 'question_checker.html', context)


def question_view(request, question_id=1):
    # Pass all approved questions to the frontend for dynamic section switching
    questions = list(Question.objects.filter(status='approved').order_by('section', 'id'))
    total_questions = len(questions)
    
    if not questions:
        messages.warning(request, "No approved questions are available at this time.")
        return redirect('rules')  # Redirect to rules or some other page
    
    if question_id > total_questions or question_id < 1:
        return redirect('question_view', question_id=1)

    # Try to get the exam_id from the first question (assuming all questions are from the same exam)
    exam_id = questions[0].exam_id if questions and questions[0].exam_id else None

    # Prepare questions data for JS
    questions_data = []
    for q in questions:
        questions_data.append({
            'id': q.id,
            'text': q.question_text,
            'options': [q.option1, q.option2, q.option3, q.option4],
            'section': q.section,
            'correct_option': q.correct_option,
            'correct_options': q.correct_options
        })

    # User answers from session
    answers = request.session.get('answers', {})
    review = request.session.get('review', [])

    # Timer
    if 'start_time' not in request.session:
        request.session['start_time'] = str(datetime.datetime.now())
        request.session['end_time'] = str(datetime.datetime.now() + datetime.timedelta(hours=3))
        request.session.modified = True

    context = {
        'questions_json': json.dumps(questions_data, cls=DjangoJSONEncoder),
        'answers_json': json.dumps(answers, cls=DjangoJSONEncoder),
        'review_json': json.dumps(review, cls=DjangoJSONEncoder),
        'start_time': request.session['start_time'],
        'end_time': request.session['end_time'],
        'total_questions': total_questions,
        'question_id': question_id,
        'username': request.user.username,
        'exam_id': exam_id,
    }
    return render(request, 'question_UI.html', context)


def result_view(request):
    score = 0
    response_data = {
        "user": request.user.username,
        "questions": []
    }

    for user_response in UserResponse.objects.filter(user=request.user):
        question = user_response.question
        selected_option = user_response.selected_option
        print(f"Question ID: {question.id}, Selected Option: {selected_option}, Correct Option: {question.correct_option}")  # Debugging

        if selected_option is not None:
            if int(selected_option) == int(question.correct_option):
                score += 4  # Add 4 marks for a correct answer
            else:
                score -= 1  # Deduct 1 mark for an incorrect answer

        response_data["questions"].append({
            "question_id": question.id,
            "question_text": question.question_text,
            "selected_option": selected_option,
            "correct_option": question.correct_option
        })

    print(f"Final Score: {score}")  # Debugging
    print(f"Response Data: {response_data}")  # Debugging

    # Save the response data as a JSON file (optional)
    user_response = UserResponse(user=request.user)
    user_response.save_responses_as_file(response_data)

    return render(request, 'result.html', {
        'score': score
    })


def successful_view(request):
    """Render the successful submission page with additional functionalities."""
    score = 0
    response_data = {
        "user": request.user.username,
        "questions": []
    }

    # Get all approved questions - we need to process ALL questions, not just the ones with responses
    all_questions = Question.objects.filter(status='approved')
    
    # First, build a dictionary of user responses for quick lookup
    user_responses = {}
    for user_response in UserResponse.objects.filter(user=request.user):
        user_responses[user_response.question.id] = user_response
    
    # Process all questions - even those without responses
    for question in all_questions:
        # Get the user response for this question if it exists
        user_response = user_responses.get(question.id, None)
        
        # Default values if no response was submitted
        selected_option = None
        selected_options = []
        selected_options_str = ""
        
        # Fill in values from user response if it exists
        if user_response:
            selected_option = user_response.selected_option
            selected_options = user_response.get_selected_options_list()
            selected_options_str = user_response.selected_options
        
        # Get correct answers
        correct_options = question.get_correct_options_list()
        
        # Calculate score if the user answered this question
        if user_response and selected_option is not None:
            # If the question has multiple correct options
            if len(correct_options) > 1:
                # Check if selected option is any of the correct ones
                if int(selected_option) in correct_options:
                    score += 4  # Full marks if any correct option is selected
                else:
                    score -= 1  # Deduct 1 mark for an incorrect answer
            # For questions with only one correct answer
            else:
                # Simple case: if the selected option is the correct one
                if int(selected_option) in correct_options:
                    score += 4  # Add 4 marks for a correct answer
                else:
                    score -= 1  # Deduct 1 mark for an incorrect answer

        # Create a detailed question response that includes all options
        question_response = {
            "question_id": question.id,
            "question_text": question.question_text,
            "options": {
                "1": question.option1,
                "2": question.option2,
                "3": question.option3,
                "4": question.option4
            },
            "selected_option": selected_option,
            "selected_options": selected_options_str,
            "correct_option": question.correct_option,
            "correct_options": question.correct_options
        }
        
        response_data["questions"].append(question_response)

    # Save the response data as a JSON file without creating a new UserResponse object
    file_path = user_response_file_path(instance=request.user, filename="response.json")
    directory = os.path.dirname(file_path)
    if not os.path.exists(directory):
        os.makedirs(directory)

    with open(file_path, "w") as json_file:
        json.dump(response_data, json_file, indent=4)

    # Render the successful page with the score
    return render(request, 'successful.html', {
        'score': score
    })


@csrf_exempt
@login_required
def submit_exam_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({"status": "error", "message": "User not authenticated. Please log in again."}, status=401)
    if request.method == 'POST':
        try:
            try:
                data = json.loads(request.body)
            except Exception as e:
                return JsonResponse({"status": "error", "message": f"Invalid JSON: {str(e)}"}, status=400)
            
            answers = data.get('answers', {})  # Default to empty dict if not provided
            review = data.get('review', [])    # Default to empty list if not provided
            exam_id = data.get('exam_id')
            
            if not exam_id:
                return JsonResponse({"status": "error", "message": "Missing 'exam_id' in request."}, status=400)
            
            # Get all questions for the current exam
            questions = Question.objects.filter(status='approved', exam_id=exam_id).order_by('section', 'id')
            print(f"[DEBUG] Saving responses for exam_id={exam_id}, total questions={questions.count()}")
            
            # Prepare response data for JSON file
            response_data = {
                "user": request.user.username,
                "exam_id": exam_id,
                "submitted_at": datetime.datetime.now().isoformat(),
                "questions": []
            }

            # Save each response to the database and prepare JSON data
            for question in questions:
                qid = str(question.id)
                selected_option = answers.get(qid)  # Will be None if not answered
                
                # Convert letter option to number if needed
                option_mapping = {'A': 1, 'B': 2, 'C': 3, 'D': 4}
                numeric_option = None
                if selected_option:
                    if isinstance(selected_option, str) and selected_option.upper() in option_mapping:
                        numeric_option = option_mapping[selected_option.upper()]
                    elif isinstance(selected_option, (int, str)) and str(selected_option).isdigit():
                        numeric_option = int(selected_option)
                
                # Create UserResponse object
                user_response = UserResponse(
                    user=request.user,
                    question=question,
                    selected_option=numeric_option,
                    selected_options=str(selected_option) if selected_option else ""
                )
                user_response.save()

                # Prepare question data for JSON
                question_response = {
                    "question_id": question.id,
                    "section": question.section,
                    "question_text": question.question_text,
                    "options": {
                        "1": question.option1,
                        "2": question.option2,
                        "3": question.option3,
                        "4": question.option4
                    },
                    "selected_option": selected_option,
                    "correct_option": getattr(question, 'correct_option', None),
                    "correct_options": getattr(question, 'correct_options', None),
                    "is_reviewed": qid in review,
                    "is_answered": selected_option is not None
                }
                response_data["questions"].append(question_response)

            # Save the complete response data as a JSON file
            try:
                # Generate file path
                file_path = user_response_file_path(instance=request.user, filename="response.json")
                directory = os.path.dirname(file_path)
                if not os.path.exists(directory):
                    os.makedirs(directory)

                # Save the JSON data to the file
                with open(file_path, "w") as json_file:
                    json.dump(response_data, json_file, indent=4)

                # Create a UserResponse object to track the file
                json_response = UserResponse(user=request.user)
                json_response.response_file.name = file_path
                json_response.save()

            except Exception as e:
                print(f"[ERROR] Failed to save JSON file: {str(e)}")
                # Continue even if JSON save fails, as we've already saved to database

            return JsonResponse({"status": "success"})
        except Exception as e:
            import traceback
            print('Error in submit_exam_view:', traceback.format_exc())
            return JsonResponse({"status": "error", "message": str(e)}, status=500)
    return JsonResponse({"status": "error", "message": "Invalid request method. Use POST."}, status=400)


@user_passes_test(is_checker)
def checker_dashboard_view(request):
    """View for the checker dashboard that displays sets that need verification"""
    
    # Get all exams with pending questions (excluding resubmitted ones)
    pending_exams = Exam.objects.filter(
        questions__status='pending',
        questions__is_resubmitted=False
    ).distinct()
    
    # Get all resubmitted questions (previously rejected, now pending again)
    resubmitted_questions = Question.objects.filter(
        status='pending',
        is_resubmitted=True
    ).select_related('exam').order_by('-id')
    
    # Get all verified exams
    verified_exams = Exam.objects.filter(questions__status='approved').distinct()
    
    # Get user profile information
    user = request.user
    
    context = {
        'pending_exams': pending_exams,
        'resubmitted_questions': resubmitted_questions,
        'verified_exams': verified_exams,
        'user': user
    }
    
    return render(request, 'checker-dashboard.html', context)


@login_required
def exam_creator_dashboard(request):
    """Dashboard for exam creators"""
    # Show all exams created by the user
    created_exams = Exam.objects.filter(created_by=request.user).order_by('-created_at')
    # Fetch all rejected questions for these exams
    rejected_questions = Question.objects.filter(exam__in=created_exams, status='rejected').select_related('exam')
    context = {
        'created_exams': created_exams,
        'rejected_questions': rejected_questions,
    }
    return render(request, 'exam_creator_dashboard.html', context)


@login_required
def maker_dashboard(request):
    """Dashboard for exam makers"""
    # Show all exams created by the user
    created_exams = Exam.objects.filter(created_by=request.user).order_by('-created_at')
    
    # Get question counts by status
    all_questions = Question.objects.filter(exam__in=created_exams)
    pending_count = all_questions.filter(status='pending').count()
    approved_count = all_questions.filter(status='approved').count()
    rejected_count = all_questions.filter(status='rejected').count()
    
    # Fetch rejected questions for display
    rejected_questions = Question.objects.filter(
        exam__in=created_exams, 
        status='rejected'
    ).select_related('exam')
    
    context = {
        'user': request.user,
        'created_exams': created_exams,
        'total_exams': created_exams.count(),
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'rejected_questions': rejected_questions,
    }
    return render(request, 'maker_dashboard.html', context)


@login_required
def edit_rejected_question(request, question_id):
    """Edit a rejected question and resubmit for approval"""
    question = get_object_or_404(Question, id=question_id)
    
    # Store the original rejection remark before any modifications
    original_rejection_remark = question.rejection_remark
    
    # Ensure the user owns this question's exam
    if question.exam.created_by != request.user:
        messages.error(request, "You don't have permission to edit this question.")
        return redirect('maker_dashboard')
    
    # Ensure the question is actually rejected
    if question.status != 'rejected':
        messages.error(request, "This question is not rejected.")
        return redirect('maker_dashboard')
    
    if request.method == 'POST':
        question.question_text = request.POST.get('question', '')
        question.option1 = request.POST.get('option1', '')
        question.option2 = request.POST.get('option2', '')
        question.option3 = request.POST.get('option3', '')
        question.option4 = request.POST.get('option4', '')
        
        # Handle multiple correct options
        correct_options = request.POST.getlist('correct_options')
        question.correct_options = ','.join(correct_options)
        
        # For backward compatibility
        if correct_options:
            question.correct_option = int(correct_options[0])
        
        # Mark as resubmitted and reset status to pending
        # Keep the rejection_remark so checkers can see the previous feedback
        question.status = 'pending'
        question.is_resubmitted = True
        # Don't clear rejection_remark - keep it for checker reference
        question.save()
        
        messages.success(request, "Question updated and resubmitted for approval.")
        return redirect('maker_dashboard')
    
    # Prepare correct options list for template
    if question.correct_options:
        correct_options_list = question.correct_options.split(',')
    elif question.correct_option:
        correct_options_list = [str(question.correct_option)]
    else:
        correct_options_list = []
    
    context = {
        'question': question,
        'correct_options_list': correct_options_list,
        'rejection_remark': original_rejection_remark,
    }
    return render(request, 'edit_rejected_question.html', context)


@login_required
def create_exam_basic(request):
    """Step 1: Basic exam details"""
    if request.method == 'POST':
        form = ExamBasicDetailsForm(request.POST)
        if form.is_valid():
            # Store form data in session for next step
            request.session['exam_basic_data'] = {
                'exam_name': form.cleaned_data['exam_name'],
                'exam_date': form.cleaned_data['exam_date'].isoformat(),
                'duration': form.cleaned_data['duration'],
            }
            return redirect('create_exam_sets')
    else:
        form = ExamBasicDetailsForm()
    
    return render(request, 'create_exam_basic.html', {'form': form})


@login_required
def create_exam_sets(request):
    """Step 2: Select approved sets"""
    from django.db.models import Q
    exam_basic_data = request.session.get('exam_basic_data')
    if not exam_basic_data:
        return redirect('create_exam_basic')
    
    # Show all set_names that have at least one approved/verified question
    approved_sets = (
        Question.objects
        .filter(Q(status='approved') | Q(is_verified=True))
        .values_list('exam__set_name', flat=True)
        .distinct()
    )
    
    if request.method == 'POST':
        form = SetSelectionForm(request.POST, approved_sets=approved_sets)
        if form.is_valid():
            request.session['exam_sets_data'] = {
                'selected_sets': form.cleaned_data['selected_sets'],
                'questions_per_set': form.cleaned_data['questions_per_set'],
            }
            return redirect('create_exam_review')
    else:
        form = SetSelectionForm(approved_sets=approved_sets)
    
    context = {
        'form': form,
        'available_sets': approved_sets,
        'exam_name': exam_basic_data['exam_name'],
        'exam_date': exam_basic_data['exam_date'],
        'duration': exam_basic_data['duration'],
    }
    return render(request, 'create_exam_sets.html', context)


@login_required
def create_exam_review(request):
    """Step 3: Only show questions from the set(s) with the exam name given in stage 1 and selected in stage 2. Only selected questions go to the final exam."""
    from django.db.models import Q
    exam_basic_data = request.session.get('exam_basic_data')
    exam_sets_data = request.session.get('exam_sets_data')
    
    if not exam_basic_data or not exam_sets_data:
        return redirect('create_exam_basic')
    
    # Only show questions from the selected sets with the given exam name
    selected_sets = exam_sets_data['selected_sets']
    exam_name = exam_basic_data['exam_name']
    available_questions = (
        Question.objects
        .filter(
            Q(exam__set_name__in=selected_sets),
            Q(exam__exam_name=exam_name),
            Q(status='approved') | Q(is_verified=True)
        )
        .select_related('exam')
        .distinct()
    )
    
    if request.method == 'POST':
        try:
            # Only allow selected questions from the available_questions queryset
            selected_question_ids = request.POST.getlist('selected_questions')
            selected_questions = available_questions.filter(id__in=selected_question_ids)
            
            # Create the new exam
            new_exam = Exam.objects.create(
                exam_name=exam_basic_data['exam_name'],
                exam_date=datetime.fromisoformat(exam_basic_data['exam_date']).date(),
                duration=exam_basic_data['duration'],
                created_by=request.user,
                is_verified=True,  # Auto-verified since it's created from approved sets
                set_name=f"Generated from {', '.join(selected_sets)}"
            )
            
            # Add only the selected questions to the new exam
            for question in selected_questions:
                Question.objects.create(
                    exam=new_exam,
                    question_text=question.question_text,
                    option1=question.option1,
                    option2=question.option2,
                    option3=question.option3,
                    option4=question.option4,
                    correct_answer=getattr(question, 'correct_answer', None),
                    correct_options=question.correct_options,
                    section=question.section,
                    is_verified=True
                )
            
            # Clear session data
            del request.session['exam_basic_data']
            del request.session['exam_sets_data']
            
            messages.success(request, f'Exam "{new_exam.exam_name}" created successfully with {selected_questions.count()} questions!')
            return redirect('exam_creator_dashboard')
            
        except Exception as e:
            messages.error(request, f'Error creating exam: {str(e)}')
    
    # Prepare review data
    total_questions = available_questions.count()
    set_details = []
    for set_name in selected_sets:
        question_count = available_questions.filter(exam__set_name=set_name).count()
        set_details.append({
            'name': set_name,
            'available': question_count,
        })
    
    context = {
        'exam_name': exam_basic_data['exam_name'],
        'exam_date': exam_basic_data['exam_date'],
        'duration': exam_basic_data['duration'],
        'set_details': set_details,
        'total_questions': total_questions,
        'available_questions': available_questions,
        'questions_per_set': exam_sets_data['questions_per_set'],
        'max_questions': len(selected_sets) * exam_sets_data['questions_per_set'],
    }
    return render(request, 'create_exam_review.html', context)