from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///projects.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

STATUSES = ['Новая', 'В работе', 'На проверке', 'Завершена']
PRIORITIES = ['Низкий', 'Средний', 'Высокий']


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    intro = db.Column(db.Text, nullable=False)
    date_start = db.Column(db.Date, nullable=False)
    date_end = db.Column(db.Date, nullable=True)

    tasks = db.relationship('Task', backref='project', lazy=True, cascade="all, delete-orphan")

    @property
    def progress(self):
        if not self.tasks:
            return 0
        completed = sum(1 for task in self.tasks if task.status == 'Завершена')
        return int((completed / len(self.tasks)) * 100)

    def __repr__(self):
        return f'<Project {self.title}>'


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default='Новая')
    priority = db.Column(db.String(20), nullable=False, default='Средний')
    assignee = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)

    def __repr__(self):
        return f'<Task {self.title}>'



@app.route('/')
def index():
    projects = Project.query.all()
    return render_template('index.html', projects=projects)


@app.route('/project/create', methods=['GET', 'POST'])
def create_project():
    if request.method == 'POST':
        title = request.form['title']
        intro = request.form['intro']
        date_start_str = request.form['date_start']
        date_end_str = request.form['date_end']

        try:
            date_start = datetime.strptime(date_start_str, '%Y-%m-%d').date()
            date_end = datetime.strptime(date_end_str, '%Y-%m-%d').date() if date_end_str else None

            if date_end and date_end < date_start:
                return "Ошибка: дата окончания не может быть раньше даты начала."

            project = Project(
                title=title,
                intro=intro,
                date_start=date_start,
                date_end=date_end
            )
            db.session.add(project)
            db.session.commit()
            return redirect(url_for('index'))
        except ValueError as e:
            return f"Ошибка формата даты: {e}"

    return render_template('create_project.html')


@app.route('/project/<int:id>')
def project_detail(id):
    project = Project.query.get_or_404(id)
    return render_template('project_detail.html', project=project, statuses=STATUSES, priorities=PRIORITIES)


@app.route('/project/<int:id>/update', methods=['GET', 'POST'])
def update_project(id):
    project = Project.query.get_or_404(id)
    if request.method == 'POST':
        project.title = request.form['title']
        project.intro = request.form['intro']
        date_start_str = request.form['date_start']
        date_end_str = request.form['date_end']

        try:
            date_start = datetime.strptime(date_start_str, '%Y-%m-%d').date()
            date_end = datetime.strptime(date_end_str, '%Y-%m-%d').date() if date_end_str else None

            if date_end and date_end < date_start:
                return "Ошибка: дата окончания не может быть раньше даты начала."

            project.date_start = date_start
            project.date_end = date_end

            db.session.commit()
            return redirect(url_for('index'))
        except ValueError as e:
            return f"Ошибка формата даты: {e}"

    return render_template('update_project.html', project=project)


@app.route('/project/<int:id>/delete')
def delete_project(id):
    project = Project.query.get_or_404(id)
    db.session.delete(project)
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/project/<int:project_id>/task/create_form')
def create_task_form(project_id):
    project = Project.query.get_or_404(project_id)
    return render_template('create_task.html', project=project, statuses=STATUSES, priorities=PRIORITIES)


@app.route('/project/<int:project_id>/task/create', methods=['POST'])
def create_task(project_id):
    project = Project.query.get_or_404(project_id)
    task = Task(
        title=request.form['title'],
        description=request.form['description'],
        status=request.form['status'],
        priority=request.form['priority'],
        assignee=request.form['assignee'],
        project_id=project_id
    )
    db.session.add(task)
    db.session.commit()
    return redirect(url_for('project_detail', id=project_id))


@app.route('/task/<int:id>/update', methods=['GET', 'POST'])
def update_task(id):
    task = Task.query.get_or_404(id)
    if request.method == 'POST':
        task.title = request.form['title']
        task.description = request.form['description']
        task.status = request.form['status']
        task.priority = request.form['priority']
        task.assignee = request.form['assignee']
        db.session.commit()
        return redirect(url_for('project_detail', id=task.project_id))
    return render_template('update_task.html', task=task, statuses=STATUSES, priorities=PRIORITIES)


@app.route('/task/<int:id>/delete')
def delete_task(id):
    task = Task.query.get_or_404(id)
    project_id = task.project_id
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('project_detail', id=project_id))

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)