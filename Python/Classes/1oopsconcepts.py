# OOP stands for Object-Oriented Programming.
# Python is an object-oriented language, allowing you to structure your code using classes and objects for better organization and reusability.


# class 
# in school there is a class and students are object of that class

class Employee:
    name = "Employee"

ob = Employee() 
print(ob.name)

class Student:
    pass 


student = Student()
student.name = "Student"

print(student.name)
print(Employee.__dict__["name"])
print(student.__dict__)

# __init__() Method 

class Car:
    def __init__(self, name, model):
        self.name = name 
        self.model = model

    def __str__(self):
        return f"name = {self.name}, model = {self.model}"

    def __repr__(self):
        return "repr"

    def paint(self, color):
        self.color = color

    def __call__(self):
        print("JKee")
        
audi = Car(name = "Audi", model = 2021)
audi1 = Car(name = "Audi", model = 2024)

audi() 
print(audi == audi1)
print(audi.name)
# print(audi.color)
audi.paint("Red")
print(audi.color)

print(audi)


# class methods
# All methods need self 

'''
magic methods or dunder methods 

__init__()	Person(...)	Runs when a new object is created
__str__()	print(obj), str(obj)	Controls the readable text shown for an object
__repr__()	repr(obj)	Controls the developer-facing representation
__eq__()	obj1 == obj2	Controls what "equal" means for the class
__add__()	obj1 + obj2	Controls what the + operator does
__len__()	len(obj)	Returns the "length" of an object
__lt__()	obj1 < obj2	Controls how objects are ordered when compared or sorted
__contains__()	item in obj	Controls what the in operator checks
__call__()	obj(...)	Lets an object be called like a function

'''
