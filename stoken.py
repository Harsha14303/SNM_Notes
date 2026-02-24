from itsdangerous import URLSafeTimedSerializer #we use timed to set time
secret_key='codegnan'
salt='Otpverify'#to add an unique element
def endata(data):
    serializer=URLSafeTimedSerializer(secret_key)#serializer is object we taken
    return serializer.dumps(data,salt=salt)

def dndata(data):
    serializer=URLSafeTimedSerializer(secret_key)#serializer is object we taken
    return serializer.loads(data,salt=salt,max_age=100)

