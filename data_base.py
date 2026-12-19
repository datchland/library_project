from datetime import date, timedelta
from sqlalchemy import Column, Date, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

engine = create_engine("sqlite:///library.db")
Session = sessionmaker(bind=engine)
Base = declarative_base()

LOAN_DAYS = 14


class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    author = Column(String, nullable=False)
    copies = Column(Integer, default=1)
    loans = relationship("Loan", back_populates="book")


class Member(Base):
    __tablename__ = "members"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    phone = Column(String, nullable=False)
    social_number = Column(String, unique=True, nullable=False)
    loans = relationship("Loan", back_populates="member")


class Loan(Base):
    __tablename__ = "loans"
    id = Column(Integer, primary_key=True)
    book_id = Column(Integer, ForeignKey("books.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    borrowed_on = Column(Date, nullable=False)
    due_on = Column(Date, nullable=False)
    returned_on = Column(Date, nullable=True)
    book = relationship("Book", back_populates="loans")
    member = relationship("Member", back_populates="loans")


Base.metadata.create_all(engine)


DEFAULT_BOOKS = [
    ("1984", "George Orwell", 3),
    ("To Kill a Mockingbird", "Harper Lee", 2),
    ("The Great Gatsby", "F. Scott Fitzgerald", 2),
    ("Pride and Prejudice", "Jane Austen", 2),
    ("The Hobbit", "J.R.R. Tolkien", 3),
    ("Dune", "Frank Herbert", 2),
    ("Brave New World", "Aldous Huxley", 1),
    ("The Catcher in the Rye", "J.D. Salinger", 1),
    ("Fahrenheit 451", "Ray Bradbury", 2),
    ("The Alchemist", "Paulo Coelho", 3),
    ("Crime and Punishment", "Fyodor Dostoevsky", 1),
    ("One Hundred Years of Solitude", "Gabriel Garcia Marquez", 2),
    ("The Little Prince", "Antoine de Saint-Exupery", 2),
    ("Sapiens", "Yuval Noah Harari", 2),
    ("Clean Code", "Robert C. Martin", 1),
]

DEFAULT_MEMBERS = [
    ("Ali Rezaei", "ali.rezaei@example.com", "555-0101", "900-11-0001"),
    ("Sara Ahmadi", "sara.ahmadi@example.com", "555-0102", "900-11-0002"),
    ("Reza Karimi", "reza.karimi@example.com", "555-0103", "900-11-0003"),
    ("Maryam Hosseini", "maryam.hosseini@example.com", "555-0104", "900-11-0004"),
    ("John Smith", "john.smith@example.com", "555-0105", "900-11-0005"),
    ("Emily Johnson", "emily.johnson@example.com", "555-0106", "900-11-0006"),
    ("Daniel Brown", "daniel.brown@example.com", "555-0107", "900-11-0007"),
    ("Sophia Garcia", "sophia.garcia@example.com", "555-0108", "900-11-0008"),
    ("Omar Hassan", "omar.hassan@example.com", "555-0109", "900-11-0009"),
    ("Lena Muller", "lena.muller@example.com", "555-0110", "900-11-0010"),
]


def seed_data():
    with Session() as s:
        if s.query(Book).count() == 0:
            for title, author, copies in DEFAULT_BOOKS:
                s.add(Book(title=title, author=author, copies=copies))
        if s.query(Member).count() == 0:
            for name, email, phone, social in DEFAULT_MEMBERS:
                s.add(Member(name=name, email=email, phone=phone, social_number=social))
        s.commit()


seed_data()


def add_book(title, author, copies):
    with Session() as s:
        s.add(Book(title=title, author=author, copies=copies))
        s.commit()


def add_member(name, email, phone, social_number):
    with Session() as s:
        if s.query(Member).filter_by(email=email).first():
            return False, "That email is already registered."
        if s.query(Member).filter_by(social_number=social_number).first():
            return False, "That social number is already registered."
        s.add(Member(name=name, email=email, phone=phone, social_number=social_number))
        s.commit()
        return True, "Member added."


def get_members():
    with Session() as s:
        return [
            {
                "id": m.id,
                "name": m.name,
                "email": m.email,
                "phone": m.phone,
                "social_number": m.social_number,
            }
            for m in s.query(Member).all()
        ]


def get_books():
    with Session() as s:
        result = []
        for b in s.query(Book).all():
            out = s.query(Loan).filter_by(book_id=b.id, returned_on=None).count()
            result.append({
                "id": b.id,
                "title": b.title,
                "author": b.author,
                "copies": b.copies,
                "available": b.copies - out,
            })
        return result


def borrow_book(book_id, member_id):
    with Session() as s:
        book = s.get(Book, book_id)
        out = s.query(Loan).filter_by(book_id=book_id, returned_on=None).count()
        if out >= book.copies:
            return False, "No copies available."

        already = s.query(Loan).filter_by(
            book_id=book_id, member_id=member_id, returned_on=None
        ).first()
        if already:
            return False, "This member already has this book."

        today = date.today()
        s.add(Loan(
            book_id=book_id,
            member_id=member_id,
            borrowed_on=today,
            due_on=today + timedelta(days=LOAN_DAYS),
        ))
        s.commit()
        return True, f"Borrowed! Due on {today + timedelta(days=LOAN_DAYS)}."


def return_book(loan_id):
    with Session() as s:
        loan = s.get(Loan, loan_id)
        loan.returned_on = date.today()
        s.commit()


def get_active_loans():
    with Session() as s:
        rows = (
            s.query(Loan, Book, Member)
            .join(Book, Loan.book_id == Book.id)
            .join(Member, Loan.member_id == Member.id)
            .filter(Loan.returned_on.is_(None))
            .all()
        )
        today = date.today()
        return [{
            "loan_id": l.id,
            "book": b.title,
            "member": m.name,
            "borrowed_on": l.borrowed_on,
            "due_on": l.due_on,
            "overdue": l.due_on < today,
        } for l, b, m in rows]


def get_member_history(member_id):
    with Session() as s:
        rows = (
            s.query(Loan, Book)
            .join(Book, Loan.book_id == Book.id)
            .filter(Loan.member_id == member_id)
            .order_by(Loan.borrowed_on.desc())
            .all()
        )
        return [{
            "book": b.title,
            "borrowed_on": l.borrowed_on,
            "due_on": l.due_on,
            "returned_on": l.returned_on,
        } for l, b in rows]