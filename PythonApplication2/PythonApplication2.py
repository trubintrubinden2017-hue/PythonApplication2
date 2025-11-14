import json
import xml.etree.ElementTree as ET
from xml.dom import minidom
from datetime import datetime
from typing import Dict, List, Optional, Any
import os


class UniversityError(Exception):
    pass


class StudentNotFoundError(UniversityError):
    """Студент не найден."""
    pass


class CourseNotFoundError(UniversityError):
    """Курс не найден."""
    pass


class DuplicateEnrollmentError(UniversityError):
    """Повторная запись на курс."""
    pass


class InvalidGradeError(UniversityError):
    """Некорректная оценка."""
    pass


class FileOperationError(UniversityError):
    """Ошибка работы с файлами."""
    pass


class Person:
    """Базовый класс для всех людей в университете."""
    
    def __init__(self, person_id: int, name: str, email: str):
        self._validate_id(person_id)
        self._validate_name(name)
        self._validate_email(email)
        
        self.person_id = person_id
        self.name = name
        self.email = email
    
    def _validate_id(self, person_id: int) -> None:
        """Проверка валидности ID."""
        if not isinstance(person_id, int) or person_id <= 0:
            raise ValueError("ID должен быть положительным целым числом")
    
    def _validate_name(self, name: str) -> None:
        """Проверка валидности имени."""
        if not name or not isinstance(name, str) or not name.strip():
            raise ValueError("Имя не может быть пустым")
    
    def _validate_email(self, email: str) -> None:
        """Проверка валидности email."""
        if not email or not isinstance(email, str) or "@" not in email:
            raise ValueError("Некорректный email")
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование объекта в словарь."""
        return {
            'person_id': self.person_id,
            'name': self.name,
            'email': self.email
        }
    
    def __str__(self) -> str:
        return f"{self.name} (ID: {self.person_id})"
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(id={self.person_id}, name='{self.name}')"


class Student(Person):
    """Класс студента."""
    
    def __init__(self, person_id: int, name: str, email: str, major: str, enrollment_year: int):
        super().__init__(person_id, name, email)
        self._validate_enrollment_year(enrollment_year)
        self._validate_major(major)
        
        self.major = major
        self.enrollment_year = enrollment_year
        self.courses: Dict[int, Optional[float]] = {}  # course_id -> grade
    
    def _validate_enrollment_year(self, year: int) -> None:
        """Проверка валидности года поступления."""
        current_year = datetime.now().year
        if not isinstance(year, int) or year < 1900 or year > current_year:
            raise ValueError(f"Год поступления должен быть целым числом между 1900 и {current_year}")
    
    def _validate_major(self, major: str) -> None:
        """Проверка валидности специальности."""
        if not major or not isinstance(major, str):
            raise ValueError("Специальность не может быть пустой")
    
    def enroll_in_course(self, course_id: int, course_name: str) -> None:
        """Запись студента на курс."""
        if course_id in self.courses:
            raise DuplicateEnrollmentError(f"Студент уже записан на курс '{course_name}'")
        self.courses[course_id] = None  # None означает, что курс еще не завершен
    
    def add_grade(self, course_id: int, grade: float) -> None:
        """Добавление оценки за курс."""
        if course_id not in self.courses:
            raise CourseNotFoundError(f"Студент не записан на курс с ID {course_id}")
        
        if not isinstance(grade, (int, float)) or not (0 <= grade <= 100):
            raise InvalidGradeError("Оценка должна быть числом в диапазоне 0-100")
        
        self.courses[course_id] = float(grade)
    
    def get_gpa(self) -> float:
        """Расчет среднего балла (GPA)."""
        if not self.courses:
            return 0.0
        
        completed_courses = [grade for grade in self.courses.values() if grade is not None]
        if not completed_courses:
            return 0.0
        
        return round(sum(completed_courses) / len(completed_courses), 2)
    
    def get_completed_courses_count(self) -> int:
        """Получение количества завершенных курсов."""
        return len([grade for grade in self.courses.values() if grade is not None])
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование объекта Student в словарь."""
        data = super().to_dict()
        data.update({
            'major': self.major,
            'enrollment_year': self.enrollment_year,
            'courses': self.courses,
            'gpa': self.get_gpa(),
            'completed_courses': self.get_completed_courses_count()
        })
        return data


class Professor(Person):
    """Класс преподавателя."""
    
    def __init__(self, person_id: int, name: str, email: str, department: str, salary: float):
        super().__init__(person_id, name, email)
        self._validate_salary(salary)
        self._validate_department(department)
        
        self.department = department
        self.salary = salary
        self.courses_taught: List[int] = []
    
    def _validate_salary(self, salary: float) -> None:
        """Проверка валидности зарплаты."""
        if not isinstance(salary, (int, float)) or salary < 0:
            raise ValueError("Зарплата должна быть неотрицательным числом")
    
    def _validate_department(self, department: str) -> None:
        """Проверка валидности кафедры."""
        if not department or not isinstance(department, str):
            raise ValueError("Кафедра не может быть пустой")
    
    def assign_course(self, course_id: int) -> None:
        """Назначение курса преподавателю."""
        if course_id not in self.courses_taught:
            self.courses_taught.append(course_id)
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование объекта Professor в словарь."""
        data = super().to_dict()
        data.update({
            'department': self.department,
            'salary': self.salary,
            'courses_taught': self.courses_taught
        })
        return data


class Course:
    """Класс курса."""
    
    def __init__(self, course_id: int, name: str, credits: int, max_students: int):
        self._validate_course_data(course_id, credits, max_students)
        self._validate_name(name)
        
        self.course_id = course_id
        self.name = name
        self.credits = credits
        self.max_students = max_students
        self.professor_id: Optional[int] = None
        self.enrolled_students: List[int] = []
    
    def _validate_course_data(self, course_id: int, credits: int, max_students: int) -> None:
        """Проверка валидности данных курса."""
        if not isinstance(course_id, int) or course_id <= 0:
            raise ValueError("ID курса должен быть положительным целым числом")
        if not isinstance(credits, int) or credits <= 0:
            raise ValueError("Кредиты должны быть положительным целым числом")
        if not isinstance(max_students, int) or max_students <= 0:
            raise ValueError("Максимальное количество студентов должно быть положительным целым числом")
    
    def _validate_name(self, name: str) -> None:
        """Проверка валидности названия курса."""
        if not name or not isinstance(name, str):
            raise ValueError("Название курса не может быть пустым")
    
    def assign_professor(self, professor_id: int) -> None:
        """Назначение преподавателя на курс."""
        self.professor_id = professor_id
    
    def enroll_student(self, student_id: int) -> None:
        """Запись студента на курс."""
        if len(self.enrolled_students) >= self.max_students:
            raise UniversityError(f"Курс '{self.name}' заполнен (максимум: {self.max_students})")
        if student_id in self.enrolled_students:
            raise DuplicateEnrollmentError(f"Студент {student_id} уже записан на курс")
        
        self.enrolled_students.append(student_id)
    
    def get_available_slots(self) -> int:
        """Получение количества свободных мест на курсе."""
        return self.max_students - len(self.enrolled_students)
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование объекта Course в словарь."""
        return {
            'course_id': self.course_id,
            'name': self.name,
            'credits': self.credits,
            'max_students': self.max_students,
            'professor_id': self.professor_id,
            'enrolled_students': self.enrolled_students,
            'available_slots': self.get_available_slots(),
            'current_enrollment': len(self.enrolled_students)
        }


class Department:
    "Класс факультета."
    
    def __init__(self, department_id: int, name: str, budget: float):
        self._validate_department_data(department_id, budget)
        self._validate_name(name)
        
        self.department_id = department_id
        self.name = name
        self.budget = budget
        self.professors: List[Professor] = []
        self.courses: List[Course] = []
    
    def _validate_department_data(self, department_id: int, budget: float) -> None:
        "Проверка валидности данных факультета."
        if not isinstance(department_id, int) or department_id <= 0:
            raise ValueError("ID факультета должен быть положительным целым числом")
        if not isinstance(budget, (int, float)) or budget < 0:
            raise ValueError("Бюджет должен быть неотрицательным числом")
    
    def _validate_name(self, name: str) -> None:
        "Проверка валидности названия факультета."
        if not name or not isinstance(name, str):
            raise ValueError("Название факультета не может быть пустым")
    
    def add_professor(self, professor: Professor) -> None:
        "Добавление преподавателя на факультет."
        if professor not in self.professors:
            self.professors.append(professor)
    
    def add_course(self, course: Course) -> None:
        "Добавление курса на факультет."
        if course not in self.courses:
            self.courses.append(course)
    
    def to_dict(self) -> Dict[str, Any]:
        """Преобразование объекта Department в словарь."""
        return {
            'department_id': self.department_id,
            'name': self.name,
            'budget': self.budget,
            'professors': [prof.to_dict() for prof in self.professors],
            'courses': [course.to_dict() for course in self.courses]
        }


class University:
    """Основной класс университета."""
    
    def __init__(self, name: str):
        self.name = name
        self.students: Dict[int, Student] = {}
        self.professors: Dict[int, Professor] = {}
        self.courses: Dict[int, Course] = {}
        self.departments: Dict[int, Department] = {}
    
    def add_student(self, student: Student) -> None:
        """Добавление студента в университет."""
        if student.person_id in self.students:
            raise UniversityError(f"Студент с ID {student.person_id} уже существует")
        self.students[student.person_id] = student
    
    def add_professor(self, professor: Professor) -> None:
        """Добавление преподавателя в университет."""
        if professor.person_id in self.professors:
            raise UniversityError(f"Преподаватель с ID {professor.person_id} уже существует")
        self.professors[professor.person_id] = professor
    
    def add_course(self, course: Course) -> None:
        """Добавление курса в университет."""
        if course.course_id in self.courses:
            raise UniversityError(f"Курс с ID {course.course_id} уже существует")
        self.courses[course.course_id] = course
    
    def add_department(self, department: Department) -> None:
        """Добавление факультета в университет."""
        if department.department_id in self.departments:
            raise UniversityError(f"Факультет с ID {department.department_id} уже существует")
        self.departments[department.department_id] = department
    
    def enroll_student_in_course(self, student_id: int, course_id: int) -> None:
        """Запись студента на курс."""
        if student_id not in self.students:
            raise StudentNotFoundError(f"Студент с ID {student_id} не найден")
        if course_id not in self.courses:
            raise CourseNotFoundError(f"Курс с ID {course_id} не найден")
        
        student = self.students[student_id]
        course = self.courses[course_id]
        
        # Записываем студента на курс и курс к студенту
        course.enroll_student(student_id)
        student.enroll_in_course(course_id, course.name)
    
    def assign_grade_to_student(self, student_id: int, course_id: int, grade: float) -> None:
        """Выставление оценки студенту за курс."""
        if student_id not in self.students:
            raise StudentNotFoundError(f"Студент с ID {student_id} не найден")
        if course_id not in self.courses:
            raise CourseNotFoundError(f"Курс с ID {course_id} не найден")
        
        self.students[student_id].add_grade(course_id, grade)
    
    def get_student_info(self, student_id: int) -> Dict[str, Any]:
        """Получение полной информации о студенте."""
        if student_id not in self.students:
            raise StudentNotFoundError(f"Студент с ID {student_id} не найден")
        
        student = self.students[student_id]
        student_data = student.to_dict()
        
        # Добавляем информацию о курсах
        course_details = []
        for course_id, grade in student.courses.items():
            if course_id in self.courses:
                course = self.courses[course_id]
                course_details.append({
                    'course_id': course_id,
                    'course_name': course.name,
                    'credits': course.credits,
                    'grade': grade,
                    'status': 'Завершен' if grade is not None else 'В процессе'
                })
        
        student_data['course_details'] = course_details
        return student_data
    
    def save_to_json(self, filename: str) -> None:
        """Сохранение данных в JSON файл."""
        try:
            data = {
                'university_name': self.name,
                'students': {str(sid): student.to_dict() for sid, student in self.students.items()},
                'professors': {str(pid): prof.to_dict() for pid, prof in self.professors.items()},
                'courses': {str(cid): course.to_dict() for cid, course in self.courses.items()},
                'departments': {str(did): dept.to_dict() for did, dept in self.departments.items()},
                'export_date': datetime.now().isoformat()
            }
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f" Данные успешно сохранены в {filename}")
            
        except (IOError, OSError, TypeError) as e:
            raise FileOperationError(f"Ошибка при сохранении в JSON: {str(e)}")
    
    def load_from_json(self, filename: str) -> None:
        """Загрузка данных из JSON файла."""
        if not os.path.exists(filename):
            raise FileOperationError(f"Файл {filename} не существует")
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.name = data['university_name']
            
            # Загрузка студентов
            self.students = {}
            for sid, student_data in data['students'].items():
                student = Student(
                    student_data['person_id'],
                    student_data['name'],
                    student_data['email'],
                    student_data['major'],
                    student_data['enrollment_year']
                )
                # Восстанавливаем курсы и оценки
                student.courses = {
                    int(course_id): float(grade) if grade is not None else None
                    for course_id, grade in student_data['courses'].items()
                }
                self.students[int(sid)] = student
            
            # Загрузка преподавателей
            self.professors = {}
            for pid, prof_data in data['professors'].items():
                professor = Professor(
                    prof_data['person_id'],
                    prof_data['name'],
                    prof_data['email'],
                    prof_data['department'],
                    prof_data['salary']
                )
                professor.courses_taught = [int(cid) for cid in prof_data['courses_taught']]
                self.professors[int(pid)] = professor
            
            # Загрузка курсов
            self.courses = {}
            for cid, course_data in data['courses'].items():
                course = Course(
                    course_data['course_id'],
                    course_data['name'],
                    course_data['credits'],
                    course_data['max_students']
                )
                course.professor_id = course_data['professor_id']
                course.enrolled_students = [int(sid) for sid in course_data['enrolled_students']]
                self.courses[int(cid)] = course
            
            # Загрузка факультетов
            self.departments = {}
            for did, dept_data in data['departments'].items():
                department = Department(
                    dept_data['department_id'],
                    dept_data['name'],
                    dept_data['budget']
                )
                # Восстанавливаем связи в отдельном методе
                self.departments[int(did)] = department
            
            print(f" Данные успешно загружены из {filename}")
            print(f" Загружено: {len(self.students)} студентов, "
                  f"{len(self.professors)} преподавателей, "
                  f"{len(self.courses)} курсов")
                  
        except (KeyError, ValueError, TypeError) as e:
            raise FileOperationError(f"Ошибка формата данных в JSON: {str(e)}")
        except (IOError, OSError) as e:
            raise FileOperationError(f"Ошибка чтения файла: {str(e)}")
    
    def save_to_xml(self, filename: str) -> None:
        """Сохранение данных в XML файл."""
        try:
            root = ET.Element('university')
            
            # Основная информация
            name_elem = ET.SubElement(root, 'name')
            name_elem.text = self.name
            
            export_date_elem = ET.SubElement(root, 'export_date')
            export_date_elem.text = datetime.now().isoformat()
            
            # Студенты
            students_elem = ET.SubElement(root, 'students')
            for student in self.students.values():
                student_elem = ET.SubElement(students_elem, 'student')
                for key, value in student.to_dict().items():
                    if key == 'courses':
                        courses_elem = ET.SubElement(student_elem, 'courses')
                        for course_id, grade in value.items():
                            course_elem = ET.SubElement(courses_elem, 'course')
                            ET.SubElement(course_elem, 'course_id').text = str(course_id)
                            grade_text = str(grade) if grade is not None else "None"
                            ET.SubElement(course_elem, 'grade').text = grade_text
                    else:
                        elem = ET.SubElement(student_elem, key)
                        elem.text = str(value)
            
            # Преподаватели
            professors_elem = ET.SubElement(root, 'professors')
            for professor in self.professors.values():
                prof_elem = ET.SubElement(professors_elem, 'professor')
                for key, value in professor.to_dict().items():
                    if key == 'courses_taught':
                        courses_elem = ET.SubElement(prof_elem, 'courses_taught')
                        for course_id in value:
                            ET.SubElement(courses_elem, 'course_id').text = str(course_id)
                    else:
                        elem = ET.SubElement(prof_elem, key)
                        elem.text = str(value)
            
            # Форматирование и сохранение XML
            xml_str = minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(xml_str)
            
            print(f" Данные успешно сохранены в {filename}")
            
        except (ET.ParseError, IOError, OSError) as e:
            raise FileOperationError(f"Ошибка при сохранении в XML: {str(e)}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Получение статистики по университету."""
        total_enrollments = sum(len(course.enrolled_students) for course in self.courses.values())
        total_gpa = sum(student.get_gpa() for student in self.students.values())
        avg_gpa = round(total_gpa / len(self.students), 2) if self.students else 0
        
        return {
            'total_students': len(self.students),
            'total_professors': len(self.professors),
            'total_courses': len(self.courses),
            'total_departments': len(self.departments),
            'total_enrollments': total_enrollments,
            'average_gpa': avg_gpa,
            'most_popular_course': max(
                self.courses.values(), 
                key=lambda c: len(c.enrolled_students)
            ).name if self.courses else "Нет курсов"
        }


def main():
    """Основная функция демонстрации работы системы."""
    university = University("Технический Университет")
    
    try:
        print(" Создание университетской системы...")
        
        # Создание студентов
        student1 = Student(1, "Иван Петров", "ivan@university.com", "Информатика", 2023)
        student2 = Student(2, "Мария Сидорова", "maria@university.com", "Математика", 2022)
        student3 = Student(3, "Алексей Иванов", "alex@university.com", "Физика", 2023)
        
        # Создание преподавателей
        prof1 = Professor(101, "Доктор Смит", "smith@university.com", "Информатика", 75000)
        prof2 = Professor(102, "Профессор Джонс", "jones@university.com", "Математика", 80000)
        
        # Создание курсов
        course1 = Course(1001, "Программирование на Python", 3, 30)
        course2 = Course(1002, "Линейная алгебра", 4, 25)
        course3 = Course(1003, "Общая физика", 5, 35)
        
        # Добавление в университет
        university.add_student(student1)
        university.add_student(student2)
        university.add_student(student3)
        university.add_professor(prof1)
        university.add_professor(prof2)
        university.add_course(course1)
        university.add_course(course2)
        university.add_course(course3)
        
        # Назначение преподавателей
        course1.assign_professor(101)
        course2.assign_professor(102)
        course3.assign_professor(101)
        
        # Запись на курсы
        university.enroll_student_in_course(1, 1001)
        university.enroll_student_in_course(2, 1001)
        university.enroll_student_in_course(2, 1002)
        university.enroll_student_in_course(3, 1003)
        
        # Выставление оценок
        university.assign_grade_to_student(1, 1001, 85.5)
        university.assign_grade_to_student(2, 1001, 92.0)
        university.assign_grade_to_student(2, 1002, 88.5)
        
        # Сохранение данных
        university.save_to_json('university_data.json')
        university.save_to_xml('university_data.xml')
        
        # Демонстрация статистики
        stats = university.get_statistics()
        print("\n Статистика университета:")
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        # Демонстрация информации о студенте
        print(f"\n Информация о студенте 2:")
        student_info = university.get_student_info(2)
        print(f"   Имя: {student_info['name']}")
        print(f"   GPA: {student_info['gpa']}")
        print(f"   Завершено курсов: {student_info['completed_courses']}")
        
        
        
    except UniversityError as e:
        print(f" Ошибка университетской системы: {e}")
    except Exception as e:
        print(f" Неожиданная ошибка: {e}")


if __name__ == "__main__":
    main()