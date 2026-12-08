username = "admin"
password = "admin123"

def login(user, pwd):
    if user == username and pwd == password:
        return "Login successful"
    return "Invalid login"
