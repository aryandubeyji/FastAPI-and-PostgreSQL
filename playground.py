"""
Python will interact with postgreSQL directly without any FastAPI routes or endpoints.
"""

import os    ## since .env is very secured file so everyone can not access that file , so to access the .env file your operating system should give permision.

from sqlalchemy import create_engine ,text , Column , String , Integer ## sqlalchemy is needed to create engine
from sqlalchemy.orm import DeclarativeBase , sessionmaker
## check if connection is made between python and PostgreSQL
from dotenv import load_dotenv

"""
STEP 1 :- get DATABASE_URL from the .env file
"""

load_dotenv()  ## It means we are targeting our .env file made in the same folder

DATABASE_URL = os.getenv("DATABASE_URL")  ## asking operating system to go to the .env file and get the value of the variable name DATABASE_URL and provide that value to DATABASE_URL of this file.

#print(DATABASE_URL)   ## checking if the DATABASE_URL is accesed or not 


"""
STEP 2 :- Engine -> The road to the database

"""

engine = create_engine(DATABASE_URL)   ## engine is created

"""
Database stores data in the form of tables , rows , columns 
.all()  ---> gives all rows
.first()  ---> first row of the table
.scaler()  ---> first value of the first row
     
"""

## check whether the connection is made or not
with engine.connect() as conn:
    version = conn.execute(text("SELECT version()")).scalar()   ##This means we are sending a query "SELECT version()" to the postgresql in the form of text and if this query reaches to postgresql then it will return the version and version will be printed here but if the version is not printed here then it means it does not reaches to postgresql and connection is not established between python and postgresql. 
    print("PostgreSQL version",version.split(",")[0])


"""
STEP 3 :-

DeclarativeBase is the Parent class from SQLALchemy that turn a normal python class into a database table

Declarative : You declare(describe) what a table looks like
Base       : It's the Parent class everything else built on top of this.

"""

class Base(DeclarativeBase):
    pass

class StudentDB(Base):
    __tablename__ = "student_records"

    id = Column(String , primary_key = True)
    name = Column(String(50) , nullable = False)
    age = Column(Integer , nullable = False)
    course = Column(String(50) , nullable =False)
    marks = Column(Integer,nullable = False)
    email = Column(String ,nullable=False , unique=True)

"""
Base.metadata :-
Contains information about all database tables defined using your Base class.
For example:
- StudentDB
- TeacherDB
- EmployeeDB

create_all() :-
Creates all registered tables in the database if they don't already exist.

bind=engine :- 
Tells SQLAlchemy which database connection/engine to use.  (Here engine is our connection)

Remember:
- engine → Connects your Python application to PostgreSQL.
- metadata → Contains your table definitions.
- create_all() → Creates those tables in PostgreSQL.

"""

Base.metadata.create_all(bind=engine)
print("Table is ready ...")


"""
STEP 4 :- Session

What is a session?
A session is an interface through which your Python application interacts with the database.
Think of it as one working session with the database.
You use it to:
- Insert records.
- Read records.
- Update records.
- Delete records.
- Commit changes.

Session = One Visit, Open, do work, commit, close

"""

SessionLocal = sessionmaker(bind=engine)  ## Creates a session factory. It does not actually create a session yet. It prepares a factory that can generate database sessions.

db = SessionLocal() ## Creates an actual database session. Now db can communicate with the database.


if db.get(StudentDB , "S001") is None:  ## checking whether the record exists , get() retrieves a record using its primary key and syntax is db.get(ModelClass , primary_key) . StudentDB is the table/Model to search while S001 is the primary key it is searching for. if record exists it(db.get(StudentDB , "S001")) will return the StudentDB object and if it does not exist it will return None.   So if id already exists then we will not go inside the if statement.

    db.add(StudentDB(
        id="S001",
        name="Aryan Dubey",
        age=20,
        course="FastAPI",
        marks=92,
        email="aryan@example.com"
    ))                              ## if Primary key "S001" does not exist then add this . Here, you create a Python object of StudentDB and add it to the session. db.add() does not immediately guarantee that the record has been permanently saved in PostgreSQL. It registers the object with the session.

    db.commit()   ## This commits the pending transaction to the database.  In simple terms, it saves your changes permanently (subject to the database transaction succeeding).


## Read it back 

for i in db.query(StudentDB).all():     ## db.query(StudentDB) → Creates a query for StudentDB records. and .all() → Retrieves all matching records. and i is an object , it will select each row one by one.
    print(i.id , i.name , i.age , i.course , i.marks , i.email)



## Update  (same things can also be performed by using query with SQL langauge like using UPDATE student_records like that.)

Aryan = db.get(StudentDB,"S001")  
print(Aryan)   ## this will give the memory location of Aryan b/c Aryan is an object

print("Before Update :")
print(Aryan.email)
print(Aryan.course)
print(Aryan.age)

print("After Update :")
Aryan.course = "AI/ML"
Aryan.age = 21
print(Aryan.email)
print(Aryan.course)
print(Aryan.age)


db.commit()



















    