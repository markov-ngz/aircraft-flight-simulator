import requests
def signup():
    create_user = requests.post("http://localhost:8000/users",json={"email":"a@gmail.com","password":"123","phone_number":"6060606060"})
    return create_user

user = signup()


