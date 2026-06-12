# ExamControl AI — Django Backend
## Online Examination Control System

### Quick Start
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
Open: http://127.0.0.1:8000/

### Demo Accounts (Password: ExamCtrl@123)
| Role    | Email                          |
|---------|--------------------------------|
| Admin   | admin@examcontrol.edu          |
| Faculty | dr.sharma@examcontrol.edu      |
| Faculty | prof.patel@examcontrol.edu     |
| Student | rahul.kumar@student.edu        |
| Student | priya.rawat@student.edu        |
| Student | deepa.patel@student.edu        |

### Portals (23 pages)
- Admin: Dashboard, Users, Faculty, Subjects, Exams, Q-Bank, Results, Proctor, Analytics
- Faculty: Dashboard, Create Exam, Monitor, Q-Bank, Results
- Student: Dashboard, Exam, Face Auth, History, Notifications, Results
- Public: Landing page, Login, Register
