import csv
import json
import os
import requests
from django.core.management.base import BaseCommand
from kids_talk.models import Topic


class Command(BaseCommand):
    help = 'Load topics from CSV file'
    
    def add_arguments(self, parser):
        parser.add_argument('--file', type=str, help='Path to CSV file',
                          default='kids_talk/management/commands/kids_learn.csv')
        parser.add_argument('--llm-url', type=str, 
                          default='http://localhost:1234/v1/chat/completions',
                          help='Local LLM server URL')
    
    def handle(self, *args, **options):
        # Store LLM URL for translation method
        self.llm_url = options['llm_url']
        
        csv_file_path = options['file']
        
        # Check if file exists
        if not os.path.exists(csv_file_path):
            self.stdout.write(
                self.style.ERROR(f'CSV file not found: {csv_file_path}')
            )
            return
        
        try:
            with open(csv_file_path, 'r', encoding='utf-8') as csvfile:
                csv_reader = csv.DictReader(csvfile)
                
                # Debug: Print available columns
                self.stdout.write(f"Available columns: {csv_reader.fieldnames}")
                
                topics_created = 0
                
                for row in csv_reader:
                    # Use the "Row" column as unit number
                    unit_number = row['\ufeffRow']
                    
                    # Get topics from the correct columns
                    topics_3_5 = row['Topics for 3-5'].split(',') if row['Topics for 3-5'] else []
                    topics_6_8 = row['Topics for 6-8'].split(',') if row['Topics for 6-8'] else []
                    topics_9_12 = row['Topics for 9-12'].split(',') if row['Topics for 9-12'] else []
                    
                    # Clean up topics (remove extra whitespace)
                    topics_3_5 = [t.strip() for t in topics_3_5 if t.strip()]
                    topics_6_8 = [t.strip() for t in topics_6_8 if t.strip()]
                    topics_9_12 = [t.strip() for t in topics_9_12 if t.strip()]
                    
                    # Create topics for each age group
                    age_groups = [
                        ('beginner', topics_3_5, '啟蒙組'),
                        ('intermediate', topics_6_8, '成長組'),
                        ('advanced', topics_9_12, '進階組')
                    ]
                    
                    for age_group, topic_list, group_name in age_groups:
                        if topic_list:  # Check if there are any topics in the list
                            # Use first topic as main title, rest as subtopics
                            main_topic = topic_list[0]
                            subtopics = topic_list[1:] if len(topic_list) > 1 else []
                            
                            # topic, created = Topic.objects.get_or_create( # for only remaining topics
                            topic, created = Topic.objects.update_or_create( # erase all topics and write again
                                unit_number=unit_number,
                                age_group=age_group,
                                defaults={
                                    'title_chinese': main_topic,
                                    'title_english': self.translate_to_english(main_topic),
                                    'subtopics': json.dumps(subtopics, ensure_ascii=False)
                                }
                            )
                            
                            if created:
                                topics_created += 1
                                self.stdout.write(f"Created topic: {main_topic} ({group_name})")
                
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully loaded {topics_created} topics')
                )
                
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(f'CSV file not found: {csv_file_path}')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error loading topics: {str(e)}')
            )

    def translate_to_english(self, chinese_text):
        """Translate Chinese text to English using local LLM server"""
        try:
            # Request payload for local LLM
            payload = {
                "model": "google/gemma-3-1b",
                "messages": [
                    {
                        "role": "system", 
                        "content": "You are a translation service. Return ONLY and ONLY the English translation of the provided Chinese text. Do not include any explanations, comments, quotation marks, or additional text."
                    },
                    {
                        "role": "user", 
                        "content": f"Translate this Chinese text to English: {chinese_text}"
                    }
                ],
                "temperature": 0.1,
                "max_tokens": 200,
                "stream": False
            }
            
            # Headers
            headers = {
                "Content-Type": "application/json"
            }
            
            # Make the API request to local LLM
            response = requests.post(self.llm_url, json=payload, headers=headers)
            response.raise_for_status()
            
            # Parse response
            result = response.json()
            translation = result['choices'][0]['message']['content'].strip()
            
            # Additional cleanup to ensure only translation is returned
            prefixes_to_remove = [
                "Translation:", "English:", "The translation is:", 
                "Here is the translation:", "Translated:", ":"
            ]
            
            for prefix in prefixes_to_remove:
                if translation.lower().startswith(prefix.lower()):
                    translation = translation[len(prefix):].strip()
            
            # Remove quotes if the entire translation is wrapped in them
            if (translation.startswith('"') and translation.endswith('"')) or \
               (translation.startswith("'") and translation.endswith("'")):
                translation = translation[1:-1].strip()
                
            return translation
            
        except requests.exceptions.ConnectionError:
            raise Exception(f"Cannot connect to local LLM server at {self.llm_url}. Make sure the server is running.")
        except requests.exceptions.RequestException as e:
            raise Exception(f"Local LLM API request failed: {str(e)}")
        except KeyError as e:
            raise Exception(f"Unexpected response format from local LLM: {str(e)}")
        except Exception as e:
            raise e