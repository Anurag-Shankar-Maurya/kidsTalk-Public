from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
import os

class Command(BaseCommand):
    help = 'Creates a superuser with specified username, email, and password, or from environment variables.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            help='The username for the superuser. If not provided, it will be read from SUPERUSER_USERNAME environment variable.',
        )
        parser.add_argument(
            '--email',
            help='The email address for the superuser. If not provided, it will be read from SUPERUSER_EMAIL environment variable.',
        )
        parser.add_argument(
            '--password',
            help='The password for the superuser. If not provided, it will be read from SUPERUSER_PASSWORD environment variable.',
        )
        parser.add_argument(
            '--age',
            type=int,
            help='The age for the superuser. If not provided, it will be read from SUPERUSER_AGE environment variable.',
        )

    def handle(self, *args, **options):
        username = options['username'] or os.environ.get('SUPERUSER_USERNAME')
        email = options['email'] or os.environ.get('SUPERUSER_EMAIL')
        password = options['password'] or os.environ.get('SUPERUSER_PASSWORD')
        age = options['age'] or os.environ.get('SUPERUSER_AGE')

        if not age:
            age = input("Age: ")
        try:
            age = int(age)
        except ValueError:
            raise CommandError('Age must be an integer.')

        if not username:
            username = input("Username: ")
        if not email:
            email = input("Email: ")
        if not password:
            password = input("Password: ")

        if not username or not email or not password or not age:
            raise CommandError('Username, email, password, and age must be provided either as arguments or environment variables.')

        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.ERROR(f'User with username "{username}" already exists.'))
            return

        User.objects.create_superuser(username, email, password, age=age)

        self.stdout.write(self.style.SUCCESS(f'Superuser "{username}" created successfully.'))
