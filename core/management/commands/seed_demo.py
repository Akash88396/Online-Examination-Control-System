"""
python manage.py seed_demo

Seeds a fully realistic ExamControl demo database:
  • 1 admin
  • 4 faculty members
  • 20 students (across 4 departments)
  • 6 subjects (assigned to faculty)
  • 80 questions across all subjects / types / difficulties
  • 8 exams (draft, scheduled, live, completed)
  • exam submissions with scores, grades, violations
  • proctor logs (face events, tab switches)
  • question flags from students
  • notifications
"""

import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from accounts.models import UserProfile
from core.models import (
    Subject, Question, Exam, ExamSubmission,
    QuestionResponse, ProctorLog, Notification,
    QuestionFlag, FaceSnapshot
)


# ── Fixture data ──────────────────────────────────────────────────────────────

FACULTY = [
    dict(first='Priya',   last='Sharma',    email='priya.sharma@examcontrol.in',   dept='Computer Science', desig='Associate Professor', emp='FAC001'),
    dict(first='Rahul',   last='Verma',     email='rahul.verma@examcontrol.in',    dept='Mathematics',      desig='Assistant Professor', emp='FAC002'),
    dict(first='Sneha',   last='Iyer',      email='sneha.iyer@examcontrol.in',     dept='Physics',          desig='Professor',           emp='FAC003'),
    dict(first='Amit',    last='Kulkarni',  email='amit.kulkarni@examcontrol.in',  dept='Electronics',      desig='Lecturer',            emp='FAC004'),
]

STUDENTS = [
    dict(first='Aarav',    last='Singh',      email='aarav.singh@student.in',      roll='CS2021001', year=3, dept='Computer Science'),
    dict(first='Diya',     last='Patel',      email='diya.patel@student.in',       roll='CS2021002', year=3, dept='Computer Science'),
    dict(first='Kabir',    last='Mehta',      email='kabir.mehta@student.in',      roll='CS2021003', year=3, dept='Computer Science'),
    dict(first='Ananya',   last='Nair',       email='ananya.nair@student.in',      roll='CS2021004', year=3, dept='Computer Science'),
    dict(first='Vikram',   last='Joshi',      email='vikram.joshi@student.in',     roll='CS2021005', year=3, dept='Computer Science'),
    dict(first='Ishaan',   last='Gupta',      email='ishaan.gupta@student.in',     roll='MA2021001', year=2, dept='Mathematics'),
    dict(first='Riya',     last='Desai',      email='riya.desai@student.in',       roll='MA2021002', year=2, dept='Mathematics'),
    dict(first='Arjun',    last='Rao',        email='arjun.rao@student.in',        roll='MA2021003', year=2, dept='Mathematics'),
    dict(first='Pooja',    last='Pillai',     email='pooja.pillai@student.in',     roll='MA2021004', year=2, dept='Mathematics'),
    dict(first='Samir',    last='Khan',       email='samir.khan@student.in',       roll='MA2021005', year=2, dept='Mathematics'),
    dict(first='Neha',     last='Reddy',      email='neha.reddy@student.in',       roll='PH2022001', year=2, dept='Physics'),
    dict(first='Rohan',    last='Tiwari',     email='rohan.tiwari@student.in',     roll='PH2022002', year=2, dept='Physics'),
    dict(first='Simran',   last='Bose',       email='simran.bose@student.in',      roll='PH2022003', year=2, dept='Physics'),
    dict(first='Harsh',    last='Mishra',     email='harsh.mishra@student.in',     roll='PH2022004', year=2, dept='Physics'),
    dict(first='Kavya',    last='Srivastava', email='kavya.srivastava@student.in', roll='EC2023001', year=1, dept='Electronics'),
    dict(first='Dhruv',    last='Pandey',     email='dhruv.pandey@student.in',     roll='EC2023002', year=1, dept='Electronics'),
    dict(first='Meera',    last='Shah',       email='meera.shah@student.in',       roll='EC2023003', year=1, dept='Electronics'),
    dict(first='Yash',     last='Chopra',     email='yash.chopra@student.in',      roll='EC2023004', year=1, dept='Electronics'),
    dict(first='Tanvi',    last='Agarwal',    email='tanvi.agarwal@student.in',    roll='EC2023005', year=1, dept='Electronics'),
    dict(first='Siddharth',last='Kumar',      email='siddharth.kumar@student.in',  roll='CS2022010', year=2, dept='Computer Science'),
]

SUBJECTS = [
    dict(code='CS301', name='Data Structures & Algorithms', dept='Computer Science', credits=4, fi=0),
    dict(code='CS302', name='Database Management Systems',  dept='Computer Science', credits=3, fi=0),
    dict(code='MA201', name='Engineering Mathematics',      dept='Mathematics',      credits=4, fi=1),
    dict(code='PH201', name='Engineering Physics',          dept='Physics',          credits=3, fi=2),
    dict(code='EC301', name='Digital Electronics',          dept='Electronics',      credits=3, fi=3),
    dict(code='CS401', name='Machine Learning Fundamentals',dept='Computer Science', credits=4, fi=0),
]

# (subject_index, text, type, opts_A/B/C/D or None, correct, difficulty, marks, explanation)
QUESTIONS_RAW = [
    # CS301 – DSA
    (0,'What is the time complexity of binary search?','mcq','O(n)','O(log n)','O(n log n)','O(1)','O(log n)','easy',2,'Binary search halves the search space each step, giving logarithmic time.'),
    (0,'Which data structure uses LIFO order?','mcq','Queue','Stack','Linked List','Tree','Stack','easy',2,'Stack follows Last-In First-Out ordering.'),
    (0,'What is the worst-case time for QuickSort?','mcq','O(n log n)','O(n)','O(n²)','O(log n)','O(n²)','medium',3,'Worst case occurs when pivot is always smallest/largest element.'),
    (0,'A complete binary tree with 15 nodes has how many leaf nodes?','mcq','6','7','8','9','8','medium',3,'Level 3 of a complete binary tree has 8 leaf nodes when n=15.'),
    (0,'Dijkstra\'s algorithm is used for?','mcq','Sorting','Shortest path','Minimum spanning tree','Graph coloring','Shortest path','easy',2,'Dijkstra finds shortest paths from a single source in a weighted graph.'),
    (0,'Which sorting algorithm is stable?','mcq','QuickSort','HeapSort','MergeSort','SelectionSort','MergeSort','medium',3,'MergeSort preserves the relative order of equal elements.'),
    (0,'Depth-First Search uses which data structure internally?','mcq','Queue','Stack','Heap','Array','Stack','easy',2,'DFS uses a stack (or recursion stack) to track vertices.'),
    (0,'What is the space complexity of MergeSort?','mcq','O(1)','O(log n)','O(n)','O(n²)','O(n)','hard',4,'MergeSort requires O(n) auxiliary space for merging.'),
    (0,'AVL trees maintain balance by keeping the height difference of subtrees at most?','mcq','0','1','2','3','1','medium',3,'AVL trees are height-balanced with |height(left)-height(right)| ≤ 1.'),
    (0,'Prim\'s algorithm builds a minimum spanning tree by?','mcq','Adding cheapest edge overall','Adding cheapest edge from visited set','Removing most expensive edge','Random selection','Adding cheapest edge from visited set','hard',4,'Prim\'s greedily adds the cheapest edge connecting visited to unvisited.'),
    (0,'Linked lists have O(1) access time for elements.','tf',None,None,None,None,'False','easy',2,'Linked lists have O(n) access time; arrays have O(1).'),
    (0,'Inserting at the head of a singly linked list is O(1).','tf',None,None,None,None,'True','easy',2,'Head insertion only updates one pointer — constant time.'),
    (0,'Explain the difference between BFS and DFS.','short',None,None,None,None,'BFS uses a queue and explores layer by layer; DFS uses a stack and explores depth-first.','medium',5,None),
    (0,'Describe the working of a Hash Table and how collisions are resolved.','long',None,None,None,None,'','hard',10,None),

    # CS302 – DBMS
    (1,'Which SQL command is used to retrieve data?','mcq','INSERT','UPDATE','SELECT','DELETE','SELECT','easy',2,'SELECT is the DML command used to query data from tables.'),
    (1,'A primary key constraint ensures?','mcq','Uniqueness only','Not NULL only','Uniqueness and Not NULL','Foreign reference','Uniqueness and Not NULL','easy',2,'Primary keys must be unique and non-null.'),
    (1,'What is a foreign key?','mcq','Key that can be NULL','Key referencing primary key of another table','Key with duplicate values','Auto-generated key','Key referencing primary key of another table','medium',3,'Foreign keys enforce referential integrity between tables.'),
    (1,'Which normal form eliminates transitive dependency?','mcq','1NF','2NF','3NF','BCNF','3NF','hard',4,'3NF removes transitive dependencies — non-key attributes depending on non-key.'),
    (1,'ACID stands for?','mcq','Atomicity, Consistency, Isolation, Durability','Array, Cache, Index, Data','Access, Control, Integrity, Design','Atomicity, Concurrency, Index, Durability','Atomicity, Consistency, Isolation, Durability','medium',3,'ACID properties ensure reliable database transactions.'),
    (1,'An SQL JOIN without a WHERE clause produces a Cartesian product.','tf',None,None,None,None,'True','medium',3,'Without conditions, CROSS JOIN produces all row combinations.'),
    (1,'Explain indexing in databases and when to use it.','short',None,None,None,None,'Indexes speed up data retrieval using B-trees or hash maps on columns. Use for frequently queried columns.','medium',5,None),

    # MA201 – Engineering Mathematics
    (2,'The derivative of sin(x) is?','mcq','sin(x)','−cos(x)','cos(x)','tan(x)','cos(x)','easy',2,'d/dx[sin(x)] = cos(x).'),
    (2,'The rank of a zero matrix is?','mcq','0','1','undefined','equal to its order','0','easy',2,'A zero matrix has no non-zero rows, so rank is 0.'),
    (2,'Laplace transform of e^(at) is?','mcq','1/(s-a)','1/(s+a)','a/(s²+a²)','s/(s²+a²)','1/(s-a)','medium',3,'L{e^(at)} = 1/(s-a) for s > a.'),
    (2,'A matrix A is said to be symmetric if?','mcq','A = A⁻¹','A = Aᵀ','A = −Aᵀ','det(A) = 0','A = Aᵀ','easy',2,'Symmetric matrix equals its own transpose.'),
    (2,'∫₀^π sin(x)dx equals?','mcq','0','1','2','π','2','medium',3,'∫₀^π sin(x)dx = [-cos(x)]₀^π = -cos(π)+cos(0) = 1+1 = 2.'),
    (2,'Every square matrix has a unique inverse.','tf',None,None,None,None,'False','medium',3,'Only non-singular (det ≠ 0) matrices have inverses.'),
    (2,'State and explain the Cayley-Hamilton theorem.','short',None,None,None,None,'Every square matrix satisfies its own characteristic equation.','hard',5,None),

    # PH201 – Physics
    (3,'The unit of electric potential is?','mcq','Ampere','Volt','Watt','Ohm','Volt','easy',2,'Electric potential is measured in Volts (J/C).'),
    (3,'Which law relates magnetic field to current?','mcq','Faraday\'s Law','Coulomb\'s Law','Ampere\'s Law','Ohm\'s Law','Ampere\'s Law','easy',2,'Ampere\'s Law: ∮B·dl = μ₀I.'),
    (3,'The speed of light in vacuum is approximately?','mcq','3×10⁶ m/s','3×10⁸ m/s','3×10¹⁰ m/s','3×10⁴ m/s','3×10⁸ m/s','easy',2,'c ≈ 2.998×10⁸ m/s.'),
    (3,'Photons are quanta of which field?','mcq','Gravitational','Electromagnetic','Strong nuclear','Weak nuclear','Electromagnetic','medium',3,'Photons are the force carriers of the electromagnetic field.'),
    (3,'The photoelectric effect was explained by?','mcq','Maxwell','Newton','Einstein','Planck','Einstein','medium',3,'Einstein explained the photoelectric effect using photon theory in 1905.'),
    (3,'Heisenberg uncertainty principle states Δx·Δp ≥ ℏ/2.','tf',None,None,None,None,'True','medium',3,'This is the precise statement of Heisenberg\'s uncertainty principle.'),
    (3,'Explain the working principle of a semiconductor p-n junction.','short',None,None,None,None,'p-n junction forms a depletion region; forward bias reduces it allowing current; reverse bias widens it blocking current.','hard',5,None),

    # EC301 – Digital Electronics
    (4,'The output of an AND gate is 1 when?','mcq','Any input is 1','All inputs are 0','All inputs are 1','Any input is 0','All inputs are 1','easy',2,'AND gate outputs 1 only when all inputs are 1.'),
    (4,'Which gate is called a universal gate?','mcq','AND','OR','NAND','XOR','NAND','medium',3,'NAND (and NOR) can implement any Boolean function.'),
    (4,'Binary 1010 in decimal is?','mcq','8','10','12','14','10','easy',2,'1×8 + 0×4 + 1×2 + 0×1 = 10.'),
    (4,'A full adder has how many inputs?','mcq','1','2','3','4','3','medium',3,'Full adder takes A, B and carry-in (3 inputs).'),
    (4,'Flip-flops are used for?','mcq','Arithmetic operations','Data storage','Signal amplification','Frequency division only','Data storage','easy',2,'Flip-flops are 1-bit memory elements.'),
    (4,'A D flip-flop samples input on the clock edge.','tf',None,None,None,None,'True','easy',2,'D flip-flop captures D on rising (or falling) clock edge.'),
    (4,'Explain the difference between combinational and sequential circuits.','short',None,None,None,None,'Combinational: output depends only on current inputs. Sequential: output depends on inputs and past state (memory).','medium',5,None),

    # CS401 – Machine Learning
    (5,'Supervised learning requires?','mcq','Unlabelled data','Labelled data','No data','Random data','Labelled data','easy',2,'Supervised learning trains on input-output pairs.'),
    (5,'Which algorithm is used for classification in linear cases?','mcq','K-Means','Logistic Regression','PCA','DBSCAN','Logistic Regression','medium',3,'Logistic Regression models class probability with a sigmoid function.'),
    (5,'Overfitting occurs when?','mcq','Model is too simple','Model performs well on training but not on test data','Model has too little data','Loss is zero','Model performs well on training but not on test data','medium',3,'Overfitting: model memorises training data, generalises poorly.'),
    (5,'Gradient descent minimizes?','mcq','Accuracy','Loss function','Precision','Recall','Loss function','easy',2,'Gradient descent iteratively reduces the loss/cost function.'),
    (5,'K-Means is an example of?','mcq','Supervised learning','Reinforcement learning','Unsupervised learning','Semi-supervised learning','Unsupervised learning','medium',3,'K-Means clusters data without labels — unsupervised.'),
    (5,'Random Forest is an ensemble of decision trees.','tf',None,None,None,None,'True','easy',2,'Random Forest combines many decision trees via bagging.'),
    (5,'Cross-validation helps in detecting overfitting.','tf',None,None,None,None,'True','medium',3,'Cross-validation evaluates model on unseen folds, revealing overfitting.'),
    (5,'Explain the bias-variance tradeoff in machine learning.','short',None,None,None,None,'High bias → underfitting; high variance → overfitting. Goal is to balance both for good generalisation.','hard',5,None),
    (5,'Describe the working of a Convolutional Neural Network for image classification.','long',None,None,None,None,'','hard',10,None),
]


def make_user(first, last, email, password, role, dept, extra=None):
    u = User.objects.create_user(
        username=email, email=email, first_name=first, last_name=last, password=password
    )
    p = u.profile
    p.role = role
    p.department = dept
    if extra:
        for k, v in extra.items():
            setattr(p, k, v)
    p.save()
    return u


class Command(BaseCommand):
    help = 'Seed realistic demo data for ExamControl'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING('⚡ Seeding demo data…'))
        now = timezone.now()

        # ── 1. Admin ──────────────────────────────────────────────────────────
        self.stdout.write('  → Creating admin…')
        admin_u = User.objects.create_superuser(
            username='admin@examcontrol.in',
            email='admin@examcontrol.in',
            password='Admin@123',
            first_name='Rajesh',
            last_name='Gupta',
        )
        p = admin_u.profile; p.role = 'admin'; p.department = 'Administration'; p.save()

        # ── 2. Faculty ────────────────────────────────────────────────────────
        self.stdout.write('  → Creating 4 faculty…')
        faculty_users = []
        for fd in FACULTY:
            u = make_user(fd['first'], fd['last'], fd['email'], 'Faculty@123', 'faculty',
                          fd['dept'], {'designation': fd['desig'], 'employee_id': fd['emp']})
            faculty_users.append(u)

        # ── 3. Students ───────────────────────────────────────────────────────
        self.stdout.write('  → Creating 20 students…')
        student_users = []
        for sd in STUDENTS:
            u = make_user(sd['first'], sd['last'], sd['email'], 'Student@123', 'student',
                          sd['dept'], {
                              'roll_number': sd['roll'],
                              'year_of_study': sd['year'],
                              'face_registered': random.choice([True, True, True, False]),
                          })
            student_users.append(u)

        # ── 4. Subjects ───────────────────────────────────────────────────────
        self.stdout.write('  → Creating 6 subjects…')
        subjects = []
        for sd in SUBJECTS:
            s = Subject.objects.create(
                code=sd['code'], name=sd['name'], department=sd['dept'],
                credits=sd['credits'], faculty=faculty_users[sd['fi']],
            )
            subjects.append(s)

        # ── 5. Questions ──────────────────────────────────────────────────────
        self.stdout.write(f'  → Creating {len(QUESTIONS_RAW)} questions…')
        questions_by_subject = {i: [] for i in range(len(subjects))}
        for raw in QUESTIONS_RAW:
            si, text, qtype, a, b, c, d, correct, diff, marks, expl = raw
            q = Question.objects.create(
                subject=subjects[si],
                created_by=faculty_users[SUBJECTS[si]['fi']],
                question_text=text,
                question_type=qtype,
                option_a=a or '',
                option_b=b or '',
                option_c=c or '',
                option_d=d or '',
                correct_answer=correct,
                difficulty=diff,
                marks=marks,
                explanation=expl or '',
            )
            questions_by_subject[si].append(q)

        # ── 6. Exams ──────────────────────────────────────────────────────────
        self.stdout.write('  → Creating 8 exams…')

        def make_exam(title, si, faculty, status, start_offset_days, duration=60,
                      total=50, pass_m=20, proctor='ai', randomize=True, q_count=10):
            start = now + timedelta(days=start_offset_days)
            end   = start + timedelta(hours=2)
            e = Exam.objects.create(
                title=title, subject=subjects[si], faculty=faculty,
                duration_minutes=duration, total_marks=total,
                pass_marks=pass_m, start_time=start, end_time=end,
                status=status, proctoring_mode=proctor,
                randomize_questions=randomize,
                instructions=f'Read all questions carefully. This is a {duration}-minute exam. '
                              f'Face proctoring is {"enabled" if proctor != "none" else "disabled"}. '
                              f'No external help allowed.',
                show_results_immediately=(status == 'completed'),
            )
            pool = questions_by_subject[si]
            selected = random.sample(pool, min(q_count, len(pool)))
            e.questions.set(selected)
            # Allow all students
            e.allowed_students.set(student_users)
            return e, selected

        exams_data = [
            ('DSA Mid-Semester Examination 2024',       0, faculty_users[0], 'completed',  -14, 90,  50, 20, 'ai',      True, 10),
            ('DBMS Unit Test — Module 3',               1, faculty_users[0], 'completed',   -7, 60,  30, 12, 'ai_live', True,  7),
            ('Engineering Mathematics Quiz 1',          2, faculty_users[1], 'completed',   -3, 45,  25, 10, 'ai',      True,  6),
            ('Digital Electronics Lab Practical',       4, faculty_users[3], 'live',         0, 120, 50, 20, 'ai',      True, 10),
            ('Machine Learning End-Sem Examination',    5, faculty_users[0], 'scheduled',    5, 180, 100,40, 'ai_live', True, 12),
            ('Engineering Physics Unit Exam',           3, faculty_users[2], 'scheduled',    3, 60,  40, 16, 'live',    True,  7),
            ('DSA Practice Test (Ungraded)',            0, faculty_users[0], 'draft',        9, 30,  20,  8, 'none',   False,  5),
            ('DBMS End-Semester Examination',           1, faculty_users[0], 'scheduled',   10, 180, 100,40, 'ai_live', True, 12),
        ]

        exams = []
        for ed in exams_data:
            e, qs = make_exam(*ed)
            exams.append((e, qs))

        # ── 7. Submissions + Responses ────────────────────────────────────────
        self.stdout.write('  → Creating submissions and responses for completed/live exams…')

        completed_exams = [(e, qs) for e, qs in exams if e.status in ('completed', 'live')]

        # Performance profiles per student (0=weak, 1=avg, 2=strong)
        perf = {}
        for i, s in enumerate(student_users):
            perf[s.id] = [0, 1, 1, 2, 2, 2, 1, 1, 0, 2, 1, 2, 0, 1, 2, 1, 0, 2, 1, 1][i]

        for exam, q_list in completed_exams:
            participants = random.sample(student_users, k=random.randint(12, 18))
            for student in participants:
                level = perf.get(student.id, 1)
                # Accuracy: weak=40-60%, avg=55-75%, strong=75-95%
                acc = {0: random.uniform(.40,.60), 1: random.uniform(.55,.75), 2: random.uniform(.75,.95)}[level]

                sub = ExamSubmission.objects.create(
                    exam=exam, student=student,
                    started_at=exam.start_time + timedelta(minutes=random.randint(0,5)),
                    total_marks=exam.total_marks,
                    status='submitted' if exam.status == 'completed' else random.choice(['started','submitted']),
                    face_verified=student.profile.face_registered,
                    violation_count=random.randint(0,5) if level == 0 else random.randint(0,2),
                    ip_address=f'192.168.{random.randint(1,5)}.{random.randint(10,200)}',
                )

                obtained = 0
                for q in q_list:
                    correct = random.random() < acc
                    if q.question_type in ('mcq', 'tf'):
                        ans = q.correct_answer if correct else random.choice(
                            [o for o in [q.option_a,q.option_b,q.option_c,q.option_d] if o and o != q.correct_answer]
                            or [q.option_a]
                        )
                        awarded = q.marks if correct else 0
                    else:
                        ans = 'Sample written answer demonstrating knowledge of the topic.'
                        awarded = round(q.marks * random.uniform(.3,.9), 1)
                        correct = None
                    QuestionResponse.objects.create(
                        submission=sub, question=q,
                        answer_given=ans, is_correct=correct,
                        marks_awarded=awarded,
                        time_spent_seconds=random.randint(30, q.marks * 60),
                        is_flagged=random.random() < .08,
                    )
                    obtained += awarded

                pct = round(float(obtained) / exam.total_marks * 100, 2) if exam.total_marks else 0
                sub.obtained_marks = obtained
                sub.percentage = pct
                sub.is_passed = pct >= exam.pass_marks
                sub.grade = _grade(pct)
                if sub.status == 'submitted':
                    sub.submitted_at = exam.start_time + timedelta(minutes=random.randint(30, exam.duration_minutes))
                sub.save()

        # ── 8. Proctor Logs ───────────────────────────────────────────────────
        self.stdout.write('  → Creating proctor logs…')
        events = [
            ('face_missing',     'high',     'Face not detected for 9 seconds'),
            ('multiple_faces',   'critical', 'Two faces detected in frame'),
            ('tab_switch',       'high',     'Student switched browser tab'),
            ('look_away',        'medium',   'Student looking away repeatedly'),
            ('face_verified',    'low',      'Face verified successfully at exam start'),
            ('exam_started',     'low',      'Exam started with AI proctoring enabled'),
            ('phone_detected',   'critical', 'Mobile phone detected in frame'),
            ('noise_detected',   'medium',   'Background noise detected'),
            ('screen_blur',      'high',     'Camera access denied by student'),
            ('object_detected',  'high',     'Suspicious object detected near student'),
        ]
        all_subs = list(ExamSubmission.objects.select_related('exam','student').all())
        for sub in all_subs:
            n_logs = sub.violation_count + random.randint(1,3)
            for _ in range(n_logs):
                et, sev, desc = random.choice(events)
                ProctorLog.objects.create(
                    submission=sub, exam=sub.exam, student=sub.student,
                    event_type=et, severity=sev, description=desc,
                    is_reviewed=random.random() < .4,
                    timestamp=sub.started_at + timedelta(minutes=random.randint(1,50))
                    if sub.started_at else timezone.now() - timedelta(minutes=random.randint(5,60)),
                )

        # ── 9. Question Flags ─────────────────────────────────────────────────
        self.stdout.write('  → Creating question flags…')
        flag_reasons = ['unclear', 'error', 'review', 'other']
        flag_notes = [
            'The options seem ambiguous.',
            'I think there might be a typo in option C.',
            'Need to come back to this one.',
            'Two options seem correct.',
            'Question wording is confusing.',
            '',
        ]
        flagged_responses = QuestionResponse.objects.filter(is_flagged=True).select_related(
            'submission__student', 'submission__exam', 'question'
        )[:30]
        for resp in flagged_responses:
            try:
                QuestionFlag.objects.create(
                    submission=resp.submission,
                    question=resp.question,
                    reason=random.choice(flag_reasons),
                    note=random.choice(flag_notes),
                    is_resolved=random.random() < .25,
                )
            except Exception:
                pass   # unique_together may fire for duplicates

        # ── 10. Notifications ─────────────────────────────────────────────────
        self.stdout.write('  → Creating notifications…')
        announcements = [
            ('Exam Schedule Released', 'The timetable for upcoming exams has been published. Please check your dashboard.'),
            ('System Maintenance', 'ExamControl will undergo scheduled maintenance on Sunday 2:00–4:00 AM IST.'),
            ('New Feature: AI Proctoring', 'AI face proctoring is now enabled for all exams. Register your face before the exam.'),
            ('Result Published', 'Results for the DSA Mid-Semester Examination are now available.'),
        ]
        for student in student_users:
            # Exam result notifications
            for sub in ExamSubmission.objects.filter(student=student, status='submitted')[:3]:
                Notification.objects.create(
                    user=student,
                    title=f'Result: {sub.exam.title}',
                    message=f'Your score: {sub.obtained_marks}/{sub.total_marks} ({sub.percentage}%) — Grade: {sub.grade}',
                    notif_type='result',
                    is_read=random.random() < .6,
                )
            # Upcoming exam notifications
            for exam, _ in exams:
                if exam.status == 'scheduled':
                    Notification.objects.create(
                        user=student,
                        title=f'Upcoming Exam: {exam.title}',
                        message=f'{exam.subject.name} exam on {exam.start_time.strftime("%d %b %Y, %H:%M")}. Duration: {exam.duration_minutes} min.',
                        notif_type='exam',
                        is_read=random.random() < .3,
                    )
            # Announcements
            for title, msg in random.sample(announcements, k=2):
                Notification.objects.create(
                    user=student, title=title, message=msg,
                    notif_type='announcement', is_read=random.random() < .5,
                )

        for faculty in faculty_users:
            Notification.objects.create(
                user=faculty,
                title='Exam Submissions Ready',
                message='Students have completed their exams. Review results and proctor logs.',
                notif_type='exam', is_read=False,
            )

        # ── Summary ───────────────────────────────────────────────────────────
        self.stdout.write(self.style.SUCCESS('\n✅ Demo data seeded successfully!\n'))
        self.stdout.write(f"  Users        : {User.objects.count()} (1 admin, {len(FACULTY)} faculty, {len(STUDENTS)} students)")
        self.stdout.write(f"  Subjects     : {Subject.objects.count()}")
        self.stdout.write(f"  Questions    : {Question.objects.count()}")
        self.stdout.write(f"  Exams        : {Exam.objects.count()}")
        self.stdout.write(f"  Submissions  : {ExamSubmission.objects.count()}")
        self.stdout.write(f"  Proctor Logs : {ProctorLog.objects.count()}")
        self.stdout.write(f"  Flags        : {QuestionFlag.objects.count()}")
        self.stdout.write(f"  Notifications: {Notification.objects.count()}")
        self.stdout.write('')
        self.stdout.write(self.style.HTTP_INFO('  🔑 Login credentials'))
        self.stdout.write(f"  Admin   : admin@examcontrol.in  / Admin@123")
        self.stdout.write(f"  Faculty : priya.sharma@examcontrol.in  / Faculty@123")
        self.stdout.write(f"  Student : aarav.singh@student.in  / Student@123")


def _grade(pct):
    pct = float(pct)
    if pct >= 90: return 'O'
    if pct >= 80: return 'A+'
    if pct >= 70: return 'A'
    if pct >= 60: return 'B+'
    if pct >= 50: return 'B'
    if pct >= 40: return 'C'
    return 'F'
