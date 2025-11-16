# Julia English Kids Talk

[![Julia English Kids Talk](https://img.shields.io/badge/KidsTalk-21.0+-violet.svg)](https://kidstalkchat.onrender.com/) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT) [![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/) [![Django](https://img.shields.io/badge/django-4.0+-green.svg)](https://www.djangoproject.com/)

An interactive and engaging web application designed to help children learn English through fun activities, games, and conversations with Julia, their friendly learning companion.

![Dashboard](julia_english/static/githubAssets/dashboard.png)

## 📖 About

Julia English Kids Talk is a comprehensive learning platform that makes English language acquisition enjoyable and effective for young learners. The application combines interactive storytelling, vocabulary games, and pronunciation practice in a child-friendly environment.

## ✨ Features

- 🎯 **Interactive Learning**: Engaging stories and lessons tailored for children
- 🎮 **Educational Games**: Vocabulary building games and interactive quizzes
- 🗣️ **Pronunciation Practice**: Voice recognition and feedback system
- 🎨 **Child-Friendly Interface**: Colorful, intuitive design optimized for young users
- 📊 **Progress Tracking**: Comprehensive monitoring for parents and teachers
- 🤖 **AI-Powered Conversations**: Smart interactions with Julia character
- 📱 **Responsive Design**: Works seamlessly across devices

![intro for chat](julia_english/static/githubAssets/intro.png)

## 🚀 Quick Start

### Prerequisites

Ensure you have the following installed:

- **Python 3.8+** - [Download Python](https://www.python.org/downloads/)
- **pip** - Python package installer (comes with Python)
- **Git** - Version control system

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/julia-english-kids-talk.git
   cd julia-english-kids-talk
   ```

2. **Set up virtual environment**
   ```bash
   # Windows
   python -m venv venv
   .\venv\Scripts\activate
   
   # macOS/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r req.txt
   ```

4. **Navigate to Django project**
   ```bash
   cd julia_english
   ```

5. **Configure environment variables**
   
   Create a `.env` file in the `julia_english` directory:
   ```bash
   OPENAI_API_KEY_JULIA=your-openai-api-key-here
   ```

6. **Set up database**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

7. **Load initial data**
   ```bash
   python manage.py load_topics
   ```

8. **Create superuser account**
   ```bash
   python manage.py create_superuser
   ```

9. **Start development server**
   ```bash
   python manage.py runserver
   ```

   Visit [http://127.0.0.1:8000](http://127.0.0.1:8000) to access the application.


![congratulations after chat learnings](julia_english/static/githubAssets/congtratulation.png)

### Production Deployment

For production environments with static file serving:

```bash
pip install -r req.txt
cd julia_english && uvicorn julia_english.asgi:application --host 0.0.0.0 --port 8000
```

## 📁 Project Structure

```
julia-english-kids-talk/
├── julia_english/
│   ├── julia_english/          # Main Django project
│   ├── kids_talk/              # Main application
│   │   ├── management/
│   │   │   └── commands/
│   │   │       └── kids_learn.csv
│   │   ├── models.py
│   │   ├── views.py
│   │   └── ...
│   ├── static/                 # Static files (CSS, JS, images)
│   ├── templates/              # HTML templates
│   ├── manage.py
│   └── requirements.txt
├── req.txt                     # Production requirements
├── README.md
└── LICENSE.txt
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY_JULIA` | OpenAI API key for AI features | Yes |
| `DEBUG` | Django debug mode | No (default: False) |

### Admin Panel

Access the Django admin panel at `/admin/` using your superuser credentials to:
- Manage learning topics and content
- Monitor user progress
- Configure application settings

## 🛠️ Development

### Running Tests
```bash
python manage.py test
```

### Code Quality
```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run linting
flake8 .

# Run type checking
mypy .
```

### Database Management
```bash
# Create new migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Reset database (development only)
python manage.py flush
```

## 🤝 Contributing

We welcome contributions from the community! Here's how you can help:

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/amazing-feature
   ```
3. **Make your changes**
4. **Write tests** for new functionality
5. **Commit your changes**
   ```bash
   git commit -m 'Add amazing feature'
   ```
6. **Push to your branch**
   ```bash
   git push origin feature/amazing-feature
   ```
7. **Open a Pull Request**

### Development Guidelines

- Follow [PEP 8](https://pep8.org/) style guidelines
- Write meaningful commit messages
- Include tests for new features
- Update documentation as needed
- Ensure all tests pass before submitting

## 📄 License

This project is licensed under the MIT License - see the [LICENSE.txt](LICENSE.txt) file for details.

## 🙏 Acknowledgments

- OpenAI for providing the AI capabilities
- Django community for the excellent framework
- All contributors who help make this project better

## 📞 Support

If you encounter any issues or have questions:

- 📫 **Issues**: [GitHub Issues](https://github.com/yourusername/julia-english-kids-talk/issues)
- 📧 **Email**: support@julia-english.com
- 💬 **Discussions**: [GitHub Discussions](https://github.com/yourusername/julia-english-kids-talk/discussions)

---

Made with ❤️ for young English learners everywhere