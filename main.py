"""
Building full API using pydantic , endpoints , postgreSQL , etc
"""

# STEP 1 :- Load DATABASE_URL from the .env file
import os
from sqlalchemy import create_engine , text , Column , String , Integer 
from sqlalchemy.orm import DeclarativeBase , sessionmaker
from dotenv import load_dotenv
from pydantic import BaseModel , Field , field_validator , computed_field , EmailStr, ConfigDict
from fastapi import HTTPException
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# STEP 2 :- Create the engine (Connection to PostgreSQL) 
engine = create_engine(DATABASE_URL)
## check if connection is made or not
with engine.connect() as conn:
    version = conn.execute(text("SELECT version()")).scalar()
    #print(version.split(",")[0])


# STEP 3 :- Base and sessionlocal 
class Base(DeclarativeBase):
    pass

SessionLocal = sessionmaker(bind=engine)

db = SessionLocal()


# STEP 4 :- Create StudentDB class (make the schema of the table in the database)
class StudentDB(Base):
    __tablename__="student_records"

    id = Column(String , primary_key=True)
    name = Column(String(50) , nullable=False)
    age = Column(Integer,nullable=False)
    course = Column(String, nullable=False)
    marks = Column(Integer,nullable=False)
    email = Column(String,unique=True ,nullable=False)

Base.metadata.create_all(bind=engine)
print("Table ready ...")


# STEP 5 :- Pydantic Schema for input (StudentCreate , StudentUpdate)
class StudentCreate(BaseModel):
    id     : str      = Field(... , examples=["S001"])
    name   : str      = Field(... , min_length=2,max_length=50)
    age    : int      = Field(... , gt=0,le=100)
    course : str      = Field(... , examples=["Python"])
    marks  : int      = Field(... , ge=0,le=100)
    email  : EmailStr = Field(... , examples=["krishna@gmail.com"])

    @field_validator("name")
    @classmethod
    def check_name(cls , value):
        if not value.replace(" ","").isalpha():
            raise ValueError("Name can only contain letters and spaces")
        return value.title()

class StudentUpdate(BaseModel):   ## id can not be updated
    
    name   : str      | None = Field(None , min_length=2,max_length=50)
    age    : int      | None = Field(None , gt=0,le=100)
    course : str      | None = Field(None , examples=["Python"])
    marks  : int      | None = Field(None , ge=0,le=100)
    email  : EmailStr | None = None 

    @field_validator("name")
    @classmethod
    def check_name(cls , value):
        if not value.replace(" ","").isalpha():
            raise ValueError("Name can only contain letters and spaces")
        return value.title()


# STEP 6 :- Pydantic Schemas for output (StudentResponse , StudentPage , Message)
class StudentResponse(StudentCreate):

    model_config = ConfigDict(from_attributes=True) ## it means that convert the python dictionary into object form otherwise self.marks can not be accessible (i.e. converting python dictionary to object)

    @computed_field
    @property
    def grade(self) ->str:
        if self.marks>=90:
            return "A+"
        elif self.marks>=80:
            return "A"
        elif self.marks>=70:
            return "B"
        elif self.marks>=60:
            return "C"
        else:
            return "F"



# STEP 7 :- get_db() , one session per request (Opens a session , give it to the endpoint , always closes it , replaces load_data/save_data)
def get_db():   # iss function ka kaam yahi hai ki ye session ko open krega aur tab tak open rkhega jab tak endpoint kaam krke wapas na aa jaaye
    db = SessionLocal()

    try:
        yield db       ## it means session opens endpoint goes to the database , do the work , and again come back , till then session is open . as soon as endpoint or api comes out of session it will be closed.

    finally:
        db.close()


# STEP 8 :- Create the FastAPI App
from fastapi import FastAPI 
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_headers=["*"],
    allow_methods=["*"]
)


# STEP 9 :- GET one student
from fastapi import Path , Query , Depends
from sqlalchemy.orm import Session

@app.get('/student/{student_id}' , response_model=StudentResponse, tags=["GET ROUTE"])  ## tags means store this endpoint in GET ROUTE named tags , so it is helpfull in storing the same type of endpoint at one place.
def get_student(
    student_id : str = Path(... , description="Student id of the student",example=["S001"]),
    db : Session  = Depends(get_db)  ## Depends(get_db) means 'before running the endpoint , run the get_db() function and give me what get_db() function is returning
):
    student= db.get(StudentDB , student_id)
    
    if student is None:
        raise HTTPException(
            status_code=404,
            detail=f"Student with id {student_id} do not exist"
        )

    return student


# STEP 10 :- POST -  create a student
from sqlalchemy.exc import IntegrityError

@app.post('/CreateStudent' , response_model=StudentResponse , status_code=201,tags=["POST ROUTE"])
def create_student(
    student : StudentCreate,
    db : Session = Depends(get_db)
):
    
    #method 1 to check already existing id
    #for i in db.get(StudentDB).all():
    #    if i.id==student.id:
    #        raise HTTPException(
    #            status_code=400,
    #            detail=f"Student id {student.id} already exist"
    #        )

    #method 2 to check already existing id
    if db.get(StudentDB,student.id):
        raise HTTPException(
            status_code=400,
            detail=f"Student id {student.id} already exists"
        )
    new_student=StudentDB(**student.model_dump())
    db.add(new_student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()   ## cancels every changes the session has made after last commit()
        raise HTTPException(
            status_code=400,
            detail=f"email id {student.email} already exists , choose another one"
        )
    db.refresh(new_student)
    return new_student


# STEP 11 : PUT - Update a student
@app.put('/StudentUpdate/{student_id}',response_model=StudentResponse , tags=["PUT ROUTE"])
def update_student(
    student : StudentUpdate,
    student_id : str = Path(... , description="ID of the student need to be updated",example=["S001"]),
    db : Session = Depends(get_db)
):
    existing = db.get(StudentDB,student_id)
    if existing is None:
        raise HTTPException(
            status_code=404,
            detail=f"ID {student_id} not found"
        )
    
    update = student.model_dump(exclude_unset=True)

    for key , value in update.items():
        setattr(existing , key , value)

    try: 
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=f"email id {student.email} already exists , choose another one"
        )
    db.refresh(existing)
    return existing
    

# STEP 12 : DELETE - selete a student
@app.delete('/DeleteStudent/{student_id}', tags=["DELETE ROUTE"])
def DeleteStudent(
    student_id : str = Path(... , description="Give id of student which you want to delete",example=["S001"]),
    db : Session = Depends(get_db)
):
    student = db.get(StudentDB , student_id)
    if student is None:
        raise HTTPException(
            status_code=404,
            detail=f"id {student_id} does not exist"
        )

    db.delete(student)
    db.commit()
    return {"message": f"student with id {student_id} deleted successfully."}


# STEP 13 : get all students (filter + sort + pagginate)
from sqlalchemy import func

SORT_FIELDS = ["name","age","marks"]
SORT_ORDER=["asc","desc"]

@app.get('/students' , tags=["GET ROUTE"])
def get_all(
    course : str | None= Query(None , description="SHow only students in this course",example=["Python"]),
    sort_by : str | None = Query(None , description="sort by name , age , marks"),
    order : str = Query("asc" , description="choose order from asc or desc"),
    page : int = Query(1 , ge=1,description="which page do you want"),
    limit : int = Query(2 , ge=1 , le=100,description="set the limit in page"),
    db : Session = Depends(get_db)
):
    if sort_by is not None and sort_by  not in SORT_FIELDS:
        raise HTTPException(
            status_code=400,
            detail=f"choose sort_by from {SORT_FIELDS}"
        )

    if order not in SORT_ORDER:
        raise HTTPException(
            status_code=400,
            detail=f"choose order from {SORT_ORDER}"
        )

    query = db.query(StudentDB)   ## it means --> SELECT * FROM student_records;

    if course:     ## it means  WHERE course == 'given course'
        query = query.filter(func.lower(StudentDB.course)==course.lower())

    total_students = query.count()

    if sort_by:
        columns = getattr(StudentDB , sort_by)   ## if sort_by = 'marks' then it will return marks column and will be stored in columns variable (simply it means StudentDB.marks).

        if order=='desc':
            query = query.order_by(columns.desc())
        else:
            query = query.order_by(columns.asc())


    else:
        query = query.order_by(StudentDB.id)   ## fixed order , so pages never repeat a student


    start = (page-1) * limit
    ## since in case of database we can not use slicing so there is no need to define end instead of that we set offset(start) -> which means that leave the first start no. of pages and then start.
    ## if offset(4) -> leave starting 4 rows then start  . basically we can say that offset tells us that from where to start . 

    students = query.offset(start).limit(limit).all()  ## .limit() tells us that when to stop . 

    ## ex query.offset(2).limit(4).all()   iska matlab hai ki starting ke 2 rows chhod do and uske baad ke 4 rows ko return kr do .all() ka matlab hai saare columns return krna hai

    return {
        "page":page,
        "limit":limit,
        "total_students":total_students,
        "students":students
    }




 
