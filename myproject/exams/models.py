from django.db import models  # type: ignore
from django.contrib.auth.models import User
import os
import json
from datetime import datetime


class Exam(models.Model):
    exam_name = models.CharField(max_length=100)
    set_name = models.CharField(max_length=10)
    number_of_questions = models.IntegerField()
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)  # Track the examiner
    created_at = models.DateTimeField(auto_now_add=True)

    # New fields for exam creation functionality
    exam_date = models.DateField(null=True, blank=True)
    duration = models.IntegerField(null=True, blank=True, help_text="Duration in minutes")
    is_verified = models.BooleanField(default=False, help_text="Whether this exam has been verified by a checker")

    def __str__(self):
        return self.exam_name


class Question(models.Model):
    # Remove the default value for the `exam` field to avoid migration issues
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions", null=True, blank=True)
    section_choices = (
        ('A', 'Section A'),
        ('B', 'Section B'),
    )
    section = models.CharField(max_length=1, choices=section_choices, default='A')
    question_text = models.TextField()
    option1 = models.CharField(max_length=200)
    option2 = models.CharField(max_length=200)
    option3 = models.CharField(max_length=200)
    option4 = models.CharField(max_length=200)
    # Replace single correct option with a field that can store multiple options
    correct_option = models.IntegerField(null=True, blank=True, help_text="Legacy field - use correct_options instead")
    correct_options = models.CharField(max_length=50, default="", help_text="Comma-separated list of correct options (e.g., '1,3,4')")
    













    
    # Fields for question checking functionality
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    checked_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                 related_name='checked_questions')
    checked_date = models.DateTimeField(null=True, blank=True)
    is_verified = models.BooleanField(default=False, help_text="Whether this question has been verified")
    rejection_remark = models.TextField(blank=True, null=True, help_text="Reason for rejection by checker")
    is_resubmitted = models.BooleanField(default=False, help_text="Whether this question was resubmitted after rejection")

    def __str__(self):
        return self.question_text
        
    def get_correct_options_list(self):
        """Return the list of correct options as integers."""
        if not self.correct_options:
            # For backward compatibility with older questions
            if self.correct_option is not None:
                return [self.correct_option]
            return []
        return [int(opt) for opt in self.correct_options.split(',') if opt.strip()]
        
    def get_correct_options_display(self):
        """Return a formatted string of correct options."""
        options = self.get_correct_options_list()
        if not options:
            return "None"
        return ", ".join([str(opt) for opt in options])
        
    def has_multiple_correct_options(self):
        """Check if the question has multiple correct options."""
        return len(self.get_correct_options_list()) > 1


def user_response_file_path(instance, filename):
    """Generate file path for user response JSON file."""
    # Use the current timestamp to avoid issues with unset submitted_at
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    username = instance.user.username if hasattr(instance, 'user') else "unknown_user"
    return f"user_responses/{username}_{timestamp}.json"


class UserResponse(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)  # Link to the user
    question = models.ForeignKey(Question, on_delete=models.CASCADE, null=True, blank=True)  # Link to the question, now nullable
    selected_option = models.IntegerField(null=True, blank=True)  # Store the user's selected option
    selected_options = models.CharField(max_length=50, blank=True, default="", help_text="Comma-separated list of selected options")
    response_file = models.FileField(upload_to=user_response_file_path, blank=True, null=True)  # JSON file
    submitted_at = models.DateTimeField(auto_now_add=True)  # Timestamp for submission

    def __str__(self):
        return f"Response by {self.user.username} for Question {self.question.id if self.question else 'N/A'}"
        
    def get_selected_options_list(self):
        """Return the list of selected options as integers."""
        if not self.selected_options:
            # For backward compatibility
            if self.selected_option is not None:
                return [self.selected_option]
            return []
        return [int(opt) for opt in self.selected_options.split(',') if opt.strip()]

    def save_responses_as_file(self, data):
        """Save responses as a JSON file."""
        # Generate the file path
        file_path = user_response_file_path(self, "response.json")

        # Ensure the directory exists
        directory = os.path.dirname(file_path)
        if not os.path.exists(directory):
            os.makedirs(directory)

        # Save the JSON data to the file
        with open(file_path, "w") as json_file:
            json.dump(data, json_file, indent=4)

        # Update the response_file field with the file path
        self.response_file.name = file_path
        self.save()