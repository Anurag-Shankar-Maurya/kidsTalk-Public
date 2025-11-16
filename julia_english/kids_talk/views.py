import json
import os
from openai import OpenAI
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.views import LogoutView
from django.shortcuts import redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from .models import User, Topic, Conversation, Message, UserProgress
from .forms import CustomUserCreationForm, UserProfileForm

# Password reset imports
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.conf import settings
from django.urls import reverse
from datetime import datetime, timedelta
from .models import PendingEmailChange, TemporaryUser # Import the new models
from django.contrib.auth.hashers import make_password # Import make_password for hashing
import secrets # Import secrets for token generation

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY_JULIA'))


def landing_page(request):
    # if request.user.is_authenticated:
    #     return redirect('kids_talk:dashboard')
    return render(request, 'kids_talk/landing.html')


def register(request):
    if request.user.is_authenticated:
        return redirect('kids_talk:dashboard')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        email = request.POST.get('email')
        username = request.POST.get('username')

        if email:
            # Check if email exists in active User accounts
            if User.objects.filter(email=email, is_active=True).exists():
                messages.error(request, '此電子郵件已被註冊。')
                return render(request, 'registration/register.html', {'form': form})
            # Check if email exists in inactive User accounts
            elif User.objects.filter(email=email, is_active=False).exists():
                messages.error(request, '此電子郵件已註冊，但尚未啟用。請檢查您的電子郵件以確認您的帳戶。')
                return render(request, 'registration/register.html', {'form': form})
            # Check if email exists in TemporaryUser accounts
            elif TemporaryUser.objects.filter(email=email).exists():
                messages.error(request, '此電子郵件已註冊，正在等待驗證。請檢查您的電子郵件以確認您的帳戶。')
                return render(request, 'registration/register.html', {'form': form})
        
        if username:
            # Check if username exists in active User accounts
            if User.objects.filter(username=username).exists():
                messages.error(request, '此用戶名已被註冊。')
                return render(request, 'registration/register.html', {'form': form})
            # Check if username exists in TemporaryUser accounts
            elif TemporaryUser.objects.filter(username=username).exists():
                messages.error(request, '此用戶名已註冊，正在等待驗證。')
                return render(request, 'registration/register.html', {'form': form})

        if form.is_valid():
            # Extract data from form
            username = form.cleaned_data['username']
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            email = form.cleaned_data['email']
            age = form.cleaned_data['age']
            password = form.cleaned_data['password2'] # Use password2 for confirmation (plaintext for testing)

            # Delete any existing temporary user with this email or username
            TemporaryUser.objects.filter(email=email).delete()
            TemporaryUser.objects.filter(username=username).delete()

            # Create TemporaryUser (storing plaintext password temporarily for debugging)
            temp_user = TemporaryUser.objects.create(
                username=username,
                first_name=first_name,
                last_name=last_name,
                email=email,
                age=age,
                password=password, # Store plaintext password for testing
            )
            
            # Generate a simple token for TemporaryUser
            token = secrets.token_urlsafe(32)
            temp_user.token = token # Store the token in the TemporaryUser model
            temp_user.save()
            
            # Create confirmation URL for TemporaryUser
            confirm_url = request.build_absolute_uri(
                reverse('kids_talk:confirm_temporary_email', kwargs={'username': temp_user.username, 'token': token})
            )
            
            # Prepare email content
            subject = f'{settings.EMAIL_SUBJECT_PREFIX}請確認您的電子郵件'
            html_message = render_to_string('registration/confirm_email.html', {
                'user': temp_user, # Pass temp_user to the template
                'confirm_url': confirm_url,
            })
            plain_message = f"""
親愛的 {temp_user.first_name} {temp_user.last_name}，

感謝您註冊 KID's TALK！請點擊以下連結確認您的電子郵件：

{confirm_url}

此連結將在 24 小時後失效。

祝您學習愉快！
Julia English 團隊
            """
            
            # Send confirmation email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[temp_user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            messages.success(request, '請檢查您的電子郵件以確認您的帳戶。')
            return redirect('kids_talk:login')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})

def confirm_temporary_email(request, username, token):
    """View to handle temporary email confirmation and create permanent user"""
    try:
        temp_user = TemporaryUser.objects.get(username=username, token=token)
    except TemporaryUser.DoesNotExist:
        temp_user = None
    
    if temp_user is not None: # Token is already checked by the query
        if not temp_user.is_expired():
            # Check if a permanent user with this email or username already exists
            if User.objects.filter(email=temp_user.email).exists():
                messages.error(request, '此電子郵件已被註冊。')
                temp_user.delete() # Clean up temporary user
                return redirect('kids_talk:register')
            if User.objects.filter(username=temp_user.username).exists():
                messages.error(request, '此用戶名已被註冊。')
                temp_user.delete() # Clean up temporary user
                return redirect('kids_talk:register')

            # Create permanent User using create_user with plaintext password
            user = User.objects.create_user(
                username=temp_user.username,
                email=temp_user.email,
                password=temp_user.password, # This is now the plaintext password from TemporaryUser
                first_name=temp_user.first_name,
                last_name=temp_user.last_name,
                age=temp_user.age,
                is_active=False # Still set to False, will be activated by confirm_email_with_terms
            )
            # No need to call user.save() after create_user

            # Create user progress
            UserProgress.objects.create(user=user)
            
            # Delete the temporary user
            temp_user.delete()

            # Redirect to the terms acceptance page with the newly created user's details
            # Generate token for the newly created permanent user
            permanent_user_token = default_token_generator.make_token(user)
            return redirect(reverse('kids_talk:confirm_email_with_terms', kwargs={'username': user.username, 'token': permanent_user_token}))
        else:
            messages.error(request, '驗證連結已過期。請重新註冊。')
            temp_user.delete() # Clean up expired temporary user
            return redirect('kids_talk:register')
    else:
        messages.error(request, '驗證連結無效。請重新註冊。')
        return redirect('kids_talk:register')

def confirm_email_with_terms(request, username, token):
    """View to handle email confirmation and terms acceptance for a newly created permanent user"""
    try:
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        user = None
    
    # Check if the user is not active and the token is valid
    if user is not None and not user.is_active and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            accept_terms = request.POST.get('accept_terms')
            receive_emails = request.POST.get('receive_emails') # This value is captured but not used for now

            if accept_terms:
                # User has accepted terms
                user.is_active = True  # User is now active
                user.save()
                messages.success(request, '您的電子郵件已成功驗證！請使用您的帳戶。')
                return redirect('kids_talk:login') # Redirect to login page as requested
            else:
                # Terms not accepted, show an error and re-render the form
                messages.error(request, '請接受條款與條件才能繼續。')
                return render(request, 'registration/confirm_email_with_terms.html', {
                    'user': user,
                    'token': token,
                    'username': username,
                    'error': 'Please accept the terms and conditions.' # This error message is for the template, not Django messages
                })
        else:
            # GET request, render the terms and conditions page
            return render(request, 'registration/confirm_email_with_terms.html', {
                'user': user,
                'token': token,
                'username': username
            })
    else:
        # If user is already active, or token is invalid/expired, or user does not exist
        if user and user.is_active:
            messages.info(request, '您的帳戶已啟用。請登入。')
            return redirect('kids_talk:login')
        else:
            messages.error(request, '驗證連結無效或已過期。請重新註冊。')
            return redirect('kids_talk:register')


def terms_and_conditions(request):
    return render(request, 'registration/terms_and_conditions.html')


@login_required
def dashboard(request):
    if not request.user.is_authenticated:
        return redirect('kids_talk:login')
    user = request.user
    progress, created = UserProgress.objects.get_or_create(user=user)
    
    # Get topics for user's age group
    topics = Topic.objects.filter(age_group=user.age_group)

    # Get completion count for each topic
    for topic in topics:
        topic.completion_count = topic.completed_conversations_count(user=request.user)
    
    # Get recent conversations
    recent_conversations = Conversation.objects.filter(user=user).order_by('-started_at')[:5]
    
    context = {
        'user': user,
        'progress': progress,
        'topics': topics,
        'recent_conversations': recent_conversations,
    }
    return render(request, 'kids_talk/dashboard.html', context)


@login_required
def profile(request):
    user = request.user
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=user)
        old_email = user.email
        new_email = request.POST.get('email')

        if new_email and new_email != old_email:
            # Check if the new email is already registered and active
            try:
                existing_user = User.objects.get(email=new_email)
                if existing_user.is_active:
                    messages.error(request, '此電子郵件已被註冊。')
                    return render(request, 'profile/profile.html', {'profile_form': form, 'user': user})
                else:
                    messages.error(request, '此電子郵件已註冊，但尚未啟用。請檢查您的電子郵件以確認您的帳戶。')
                    return render(request, 'profile/profile.html', {'profile_form': form, 'user': user})
            except User.DoesNotExist:
                pass # Email not found for other users, proceed with modification

            # If email is changed, create a pending email change entry
            if form.is_valid():
                # Delete any existing pending email changes for this user
                PendingEmailChange.objects.filter(user=user).delete()

                # Create a new pending email change entry
                pending_change = PendingEmailChange.objects.create(
                    user=user,
                    new_email=new_email,
                    token=default_token_generator.make_token(user)
                )

                confirm_url = request.build_absolute_uri(
                    reverse('kids_talk:email_change_confirm', kwargs={'username': user.username, 'token': pending_change.token})
                )
                
                subject = f'{settings.EMAIL_SUBJECT_PREFIX}請確認您的電子郵件變更'
                html_message = render_to_string('profile/email_change_view.html', {
                    'user': user,
                    'new_email': new_email,
                    'confirm_url': confirm_url,
                    'year': datetime.now().year,
                })
                plain_message = f"""
親愛的 {user.first_name} {user.last_name}，

我們收到了一個請求，要將您的帳戶電子郵件地址更改為 {new_email}。
請點擊以下連結來確認此更改：

{confirm_url}

此連結將在 24 小時後失效。

如果您沒有請求此更改，請忽略此電子郵件。

祝您學習愉快！
Julia English 團隊
                """
                send_mail(
                    subject=subject,
                    message=plain_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[new_email],
                    html_message=html_message,
                    fail_silently=False,
                )
                messages.success(request, '確認電子郵件已發送到您的新電子郵件地址。請檢查您的收件箱。')
                # Do not redirect, let the profile page re-render with the success message and popup
                return render(request, 'profile/profile.html', {'profile_form': form, 'user': user})
            else:
                # Form is not valid, re-render with errors
                messages.error(request, '請修正表單中的錯誤。')
                return render(request, 'profile/profile.html', {'profile_form': form, 'user': user})
        
        # If email was NOT changed, but other profile fields were
        if form.is_valid():
            form.save()
            messages.success(request, '您的個人檔案已成功更新！')
            return redirect('kids_talk:profile') # Redirect to the profile page itself
        else:
            messages.error(request, '請修正表單中的錯誤。')
            return render(request, 'profile/profile.html', {'profile_form': form, 'user': user})

    else: # GET request
        form = UserProfileForm(instance=user)
    
    context = {
        'profile_form': form,
        'user': user,
    }
    return render(request, 'profile/profile.html', context)


def email_change_confirm(request, username, token):
    """View to handle email change confirmation"""
    try:
        user = User.objects.get(username=username)
        pending_change = PendingEmailChange.objects.get(user=user, token=token)
    except (User.DoesNotExist, PendingEmailChange.DoesNotExist):
        user = None
        pending_change = None
    
    if user is not None and pending_change is not None and not pending_change.is_expired():
        if request.method == 'POST':
            # Update the user's email with the new email from pending_change
            user.email = pending_change.new_email
            user.save(update_fields=['email'])
            
            # Delete the pending change entry
            pending_change.delete()
            
            messages.success(request, '您的電子郵件地址已成功更新！')
            return redirect('kids_talk:login') # Or redirect to profile page
        else:
            # GET request, render the confirmation page
            return render(request, 'profile/email_change_confirm.html', {
                'validlink': True,
                'user': user,
                'new_email': pending_change.new_email, # Pass the new email to the template
            })
    else:
        messages.error(request, '電子郵件變更連結無效或已過期。')
        return render(request, 'profile/email_change_confirm.html', {
            'validlink': False,
            'user': user, # Pass user even if link is invalid for consistent template rendering
        })


@login_required
def chat(request, topic_id, conv_id=None):
    topic = get_object_or_404(Topic, id=topic_id)
    
    if conv_id:
        conversation = get_object_or_404(Conversation, id=conv_id, user=request.user)
    else:
        conversation = Conversation.objects.create(
            user=request.user,
            topic=topic,
            started_at=timezone.now(),
            mode='conversation' # Default to 'conversation' mode for new chats
        )
    
    # If the conversation has no messages (newly created), generate AI welcome message
    # if not conversation.messages.exists():
    #     # Define the path to the prompts directory
    #     prompts_dir = os.path.join(os.path.dirname(__file__), 'prompts')
    #     prompt_filename = f"{conversation.mode}.txt"
    #     prompt_path = os.path.join(prompts_dir, prompt_filename)

    #     try:
    #         with open(prompt_path, 'r', encoding='utf-8') as f:
    #             system_message = f.read()
            
    #     except FileNotFoundError:
    #         # Fallback to a generic prompt if a specific one isn't found
    #         system_message = "You are a friendly English teacher for kids."

        user_message = f"""Welcome the child to the topic {topic.title_english} and ask an initial question.
        RESPONSE FORMAT:
        You MUST respond in valid JSON format following this exact schema:
            {{
            "english": "your response in English (under 50 words)",
            "chineseTraditional": "your response translated to Chinese (traditional)",
            "suggestions": ["suggestion 1", "suggestion 2", "suggestion 3"]
            }}
        """


        try:
            response = client.chat.completions.create(
                model="gpt-4.1-nano",
                messages=[
                    # {"role": "system", "content": system_message},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=200
            )
            
            ai_message = response.choices[0].message.content
            
            # Validate the JSON response
            try:
                json.loads(ai_message)  # This will raise an error if not valid JSON
                Message.objects.create(
                    conversation=conversation,
                    is_from_user=False,
                    content=ai_message,
                    timestamp=timezone.now()
                )
            except json.JSONDecodeError:
                # Fallback if the response isn't valid JSON
                fallback_msg = json.dumps({
                    "english": f"Hello! Let's talk about {topic.title_english}!",
                    "chineseTraditional": f"你好！我們來談談 {topic.title_chinese}!",
                    "suggestions": [
                        f"I like {topic.title_english}",
                        f"Tell me about {topic.title_english}",
                        f"What's your favorite part about {topic.title_english}?"
                    ]
                })
                Message.objects.create(
                    conversation=conversation,
                    is_from_user=False,
                    content=fallback_msg,
                    timestamp=timezone.now()
                )
                
        except Exception as e:
            print(f"Error generating welcome message: {str(e)}")
            # Create a fallback message if API fails
            fallback_msg = json.dumps({
                "english": f"Welcome! Let's learn about {topic.title_english} together!",
                "chineseTraditional": f"歡迎！讓我們來學習關於 {topic.title_chinese} 一起！",
                "suggestions": [
                    f"I want to learn about {topic.title_english}",
                    f"What is {topic.title_english}?",
                    f"Can we talk about {topic.title_english}?"
                ]
            })
            Message.objects.create(
                conversation=conversation,
                is_from_user=False,
                content=fallback_msg,
                timestamp=timezone.now()
            )
    
    messages = conversation.messages.all().order_by('timestamp')
    
    context = {
        'topic': topic,
        'conversation': conversation, # The conversation object (including its 'mode') is passed to the template
        'messages': messages,
    }
    return render(request, 'kids_talk/chat.html', context)

@csrf_exempt
@login_required
def send_message(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        conversation_id = data.get('conversation_id')
        user_message = data.get('message')
        is_voice = data.get('is_voice', False)
        
        conversation = get_object_or_404(Conversation, id=conversation_id, user=request.user)
        
        # Save user message
        Message.objects.create(
            conversation=conversation,
            is_from_user=True,
            content=user_message,
            is_voice=is_voice
        )
        
        # Define the path to the prompts directory
        prompts_dir = os.path.join(os.path.dirname(__file__), 'prompts')
        prompt_filename = f"{conversation.mode}.txt"
        prompt_path = os.path.join(prompts_dir, prompt_filename)

        try:
            with open(prompt_path, 'r', encoding='utf-8') as f:
                prompt_template = f.read()

            # Get the topic object
            topic = conversation.topic

            # Format the prompt template with dynamic values
            # The prompt files use placeholders like {conversation.mode} and {topic.title_english}
            system_message = prompt_template.replace(
                '{conversation.mode}', conversation.mode
            ).replace(
                '{topic.title_english}', topic.title_english
            )
        except FileNotFoundError:
            # Fallback to a generic prompt if a specific one isn't found
            system_message = "You are a friendly English teacher for kids."
        except KeyError as e:
            # Handle cases where a placeholder in the template is not provided in the format dict
            print(f"KeyError formatting prompt template: {e}")
            system_message = "Error formatting prompt. Please check system configuration."
        except Exception as e:
            print(f"An unexpected error occurred during prompt formatting: {e}")
            system_message = "An error occurred while preparing the prompt."
        
        # To make it contextual, include history
        history = [{"role": "system", "content": system_message}]
        for msg in conversation.messages.order_by('timestamp'):
            role = "user" if msg.is_from_user else "assistant"
            history.append({"role": role, "content": msg.content})
        history.append({"role": "user", "content": user_message})
        
        # Generate AI response
        try:
            response = client.chat.completions.create(
                model="gpt-4.1-nano",
                messages=history,
                max_tokens=200
            )
            
            ai_message_content = response.choices[0].message.content
            
            # Validate and process AI response
            try:
                ai_response_data = json.loads(ai_message_content)
                english_text = ai_response_data.get('english')
                
                if not english_text:
                    # If 'english' key is missing or empty, use fallback
                    raise ValueError("English text missing in AI response")
                
                # If valid, save the original JSON content
                message_content_to_save = ai_message_content

            except (json.JSONDecodeError, ValueError) as e:
                # Fallback if the response isn't valid JSON or 'english' is missing
                print(f"Error processing AI response: {e}. Using fallback.")
                # Use conversation.topic for fallback
                fallback_msg_data = {
                    "english": f"Hello! Let's talk about {conversation.topic.title_english}!",
                    "chineseTraditional": f"你好！我們來談談 {conversation.topic.title_chinese}!",
                    "suggestions": [
                        f"I like {conversation.topic.title_english}",
                        f"Tell me about {conversation.topic.title_english}",
                        f"What's your favorite part about {conversation.topic.title_english}?"
                    ]
                }
                message_content_to_save = json.dumps(fallback_msg_data)
            
            # Save the processed message content
            ai_message = Message.objects.create(
                conversation=conversation,
                is_from_user=False,
                content=message_content_to_save, # Save the processed content
                timestamp=timezone.now()
            )
            
            # Update user progress
            progress = UserProgress.objects.get(user=request.user)
            progress.update_progress()
            
            return JsonResponse({
                'success': True,
                'ai_response': ai_message_content, # This should probably be the processed content too, or just the english part?
                'message_id': ai_message.id
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})


@csrf_exempt
@login_required
def generate_tts(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        message_id = data.get('message_id')

        try:
            message = get_object_or_404(Message, id=message_id)
            
            # Check if audio file exists on filesystem
            if message.audio_file:
                audio_file_path = os.path.join(settings.MEDIA_ROOT, message.audio_file)
                if os.path.exists(audio_file_path):
                    audio_url = request.build_absolute_uri(settings.MEDIA_URL + message.audio_file)
                    return JsonResponse({'success': True, 'audio_url': audio_url})

            # Generate new audio if file doesn't exist
            text_to_speak = json.loads(message.content).get('english')
            if not text_to_speak:
                return JsonResponse({'success': False, 'error': 'No English text to speak.'})

            response = client.audio.speech.create(
                model="tts-1",
                voice="nova",
                input=text_to_speak,
                instructions="Cheerful and positive tone, Slow down speed",
                response_format="mp3"
            )

            # Ensure audio directory exists
            audio_dir = os.path.join(settings.MEDIA_ROOT, 'audio')
            os.makedirs(audio_dir, exist_ok=True)
            
            file_path = os.path.join(audio_dir, f'{message.id}.mp3')
            response.stream_to_file(file_path)

            # Store relative path in database
            message.audio_file = f'audio/{message.id}.mp3'
            message.save()

            audio_url = request.build_absolute_uri(settings.MEDIA_URL + message.audio_file)
            return JsonResponse({'success': True, 'audio_url': audio_url})

        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    if message.audio_file and os.path.exists(audio_file_path):
        audio_url = request.build_absolute_uri(settings.MEDIA_URL + message.audio_file)
        
        # Add timestamp to bust cache
        import time
        cache_buster = int(time.time())
        audio_url += f'?v={cache_buster}'
        
        return JsonResponse({'success': True, 'audio_url': audio_url})

    return JsonResponse({'success': False, 'error': 'Invalid request'})


@csrf_exempt
@login_required
def complete_topic(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        conversation_id = data.get('conversation_id')
        
        conversation = get_object_or_404(Conversation, id=conversation_id, user=request.user)
        
        # Get all messages from this conversation
        messages = conversation.messages.all().order_by('timestamp')
        conversation_text = "\n".join([
            f"{'User' if msg.is_from_user else 'Q妹'}: {msg.content}" 
            for msg in messages
        ])

        system_prompt = f"""
You are an educational assistant.
Summarize what the student learned in this English conversation.
Be encouraging and highlight their progress. Write in both English and Chinese.
Response format:
"
**Summary of Learning**
(summary of learning in english)

**學習總結**
(學習的總結)
"
        """

        # Generate summary using AI
        try:
            response = client.chat.completions.create(
                model="gpt-4.1-nano",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Summarize this learning conversation:\n{conversation_text}"}
                ],
                max_tokens=8192
            )
            
            summary = response.choices[0].message.content
            
            # Mark conversation as completed
            conversation.is_completed = True
            conversation.completed_at = timezone.now()
            conversation.summary = summary
            conversation.save()
            
            # Update progress
            progress = UserProgress.objects.get(user=request.user)
            progress.update_progress()
            
            return JsonResponse({
                'success': True,
                'summary': summary,
                'redirect_url': f'/congratulations/{conversation.user.username}/{conversation.id}/'
            })
            
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            })
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})


def congratulations(request, username, conversation_id):
    user = get_object_or_404(User, username=username)
    conversation = get_object_or_404(Conversation, id=conversation_id, user=user)
    
    # Get next topic suggestion
    current_topic = conversation.topic
    next_topics = Topic.objects.filter(
        age_group=user.age_group
    ).exclude(id=current_topic.id)[:3]

    for topic in next_topics:
        topic.completion_count = topic.completed_conversations_count(user=request.user)
    
    context = {
        'conversation': conversation,
        'next_topics': next_topics,
    }
    return render(request, 'kids_talk/congratulations.html', context)


# Password Reset Views
def forgot_password(request):
    """View to handle forgot password form submission"""
    if request.method == 'POST':
        email = request.POST.get('email')
        
        try:
            user = User.objects.get(email=email)
            
            # Generate token and uid
            token = default_token_generator.make_token(user)
            # uid = urlsafe_base64_encode(force_bytes(user.pk))
            
            # Create reset URL
            reset_url = request.build_absolute_uri(
                f'/reset-password/{user.username}/{token}/'

            )
            
            # Prepare email content
            subject = f'{settings.EMAIL_SUBJECT_PREFIX}密碼重設請求'
            
            # HTML email content
            html_message = render_to_string('registration/forgot_email.html', {
                'user': user,
                'reset_url': reset_url,
            })
            
            # Plain text fallback
            plain_message = f"""
親愛的 {user.first_name} {user.last_name}，

我們收到了您的密碼重設請求。請點擊以下連結來重設您的密碼：

{reset_url}

此連結將在 24 小時後失效。

如果您沒有要求重設密碼，請忽略此郵件。

祝您學習愉快！
Julia English 團隊
            """
            
            # Send email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                html_message=html_message,
                fail_silently=False,
            )
            
            messages.success(request, '密碼重設連結已發送到您的電子郵件。請檢查您的收件箱。')
            return redirect('kids_talk:login')
            
        except User.DoesNotExist:
            messages.error(request, '找不到與此電子郵件相關聯的帳戶。')
        except Exception as e:
            messages.error(request, f'發送郵件時發生錯誤：{str(e)}')
    
    return render(request, 'registration/forgot_password.html')


def reset_password(request, username, token):
    """View to handle password reset with token validation"""
    try:
        # uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(username=username)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    
    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            password1 = request.POST.get('password1')
            password2 = request.POST.get('password2')
            
            if password1 and password2:
                if password1 == password2:
                    if len(password1) >= 8:
                        user.set_password(password1)
                        user.save()
                        messages.success(request, '密碼重設成功！請使用新密碼登入。')
                        return redirect('kids_talk:login')
                    else:
                        messages.error(request, '密碼長度至少需要 8 個字符。')
                else:
                    messages.error(request, '兩次輸入的密碼不一致。')
            else:
                messages.error(request, '請填寫所有必填欄位。')
        
        return render(request, 'registration/reset_password.html', {
            'validlink': True,
            'user': user
        })
    else:
        return render(request, 'registration/reset_password.html', {
            'validlink': False
        })

@csrf_exempt
@login_required
def update_mode(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            conversation_id = data.get('conversation_id')
            new_mode = data.get('mode')

            conversation = get_object_or_404(Conversation, id=conversation_id, user=request.user)
            conversation.mode = new_mode
            conversation.save()

            return JsonResponse({'success': True})

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON'})
        except Conversation.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Conversation not found'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
