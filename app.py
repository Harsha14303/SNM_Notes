from flask import Flask,request,url_for,redirect,render_template,flash,session,send_file
from flask_session import Session#22-1-26
from otp import genotp
import flask_excel as excel
from stoken import endata,dndata
from cmail import send_mail
import mysql.connector
#from mysql.connector import (connection)
from io import BytesIO
import re
# we ue ubuntu so chnge sql user
# mydb=mysql.connector.connect(user='flaskuser',host='localhost',password='Flask@123',database='flaskdb')
mydb=mysql.connector.connect(user='root',host='localhost',password='admin',database='snm089')

app=Flask(__name__)
excel.init_excel(app)
app.secret_key='code9'#can give any code which secret
app.config['SESSION_TYPE']='filesystem'
Session(app)#22-1-26
@app.route("/")
def home():
    return render_template("Welcome.html")
@app.route("/register",methods=["GET","POST"])  
def register():
    if request.method=="POST":
        username=request.form["uname"]
        useremail=request.form["uemail"]
        userpassword=request.form['upassword']#to stop otp before checking if register account used before
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*)from users where useremail=%s',[useremail])
            count_email=cursor.fetchone()#(1,)or (0,)
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not verify email')
            return redirect(url_for('register'))
        else:
            if count_email[0]==0:
                server_otp=genotp()
                userdata={'username':username,'useremail':useremail,'userpassword':userpassword,'server_otp':server_otp}
                subject='OTP fot SUM_APP'
                body=f'use the given otp for user registration {server_otp}'
                send_mail(to=useremail,subject=subject,body=body)
                flash('OTP has sent to given mail')
                # return 'otp has sent mail'
                 #serialization below server_otp=endata(data=server_otp)
                return redirect(url_for('otpverify',var_data=endata(data=userdata)))
            elif count_email[0]==1:
                flash('Email already Existed')

    return render_template("register.html") 
#here we accepts the variable 
@app.route('/otpverify/<var_data>',methods=['GET','POST'])#@app.route('/otpverify/server_otp',methods=['GET','POST'])
def otpverify(var_data):
    if request.method=='POST':
        user_otp=request.form['userotp']
        try:
            user_data=dndata(var_data)#{'username':username,'useremail':useremail,'userpassword':userpassword,'server_otp':server_otp}
        except Exception as e:
            print(e)
            flash('Could not verify opt pls re check')
            return redirect(url_for('register'))
        else:
            if user_data['server_otp']==user_otp:
                #database here
                cursor=mydb.cursor()#mysql cursor
                cursor.execute('insert into users(username,useremail,userpassword) value(%s,%s,%s)',[user_data['username'],user_data['useremail'],user_data['userpassword']])
                mydb.commit()
                flash('user details stored')
                return redirect(url_for('login'))
            else:
                flash('otp is wrong')
    return render_template('otp.html') 
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        login_useremail=request.form.get('uemail').strip()#we can use cursor until we close it
        login_password=request.form.get('upassword').strip()
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where useremail=%s',[login_useremail])
            count_email=cursor.fetchone()#(1,)or(0,)
            #cursor.close()
        except Exception as e:
            print(e)
            flash('could not connect to do')
            return redirect(url_for("login"))
        else:
            if count_email[0]==1:
                cursor.execute('Select userpassword from users where useremail=%s',[login_useremail])
                stored_password=cursor.fetchone()#(123,)
                cursor.close()
                if stored_password[0]==login_password:
                    flash('Login successfully')
                    session['user']=login_useremail
                    return redirect(url_for("dashboard"))
                else:
                    flash('password invalid')
                    return redirect(url_for("login"))
            else:
                flash('user not found pls register')
    return render_template('Login.html')
@app.route('/dashboard')
def dashboard():
    if session.get('user'):
        return render_template('dashboard.html')
    else:
        flash('pls login to get dashboard')
        redirect(url_for('login'))
@app.route('/addnotes',methods=['GET','POST'])
def addnotes():
    if session.get('user'):
        if request.method=='POST':
            title=request.form.get('title').strip()
            notesContent=request.form.get('content').strip()
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select userid from users where useremail=%s',[session.get('user')])
                user_id=cursor.fetchone()
                if user_id:
                    cursor.execute('insert into notesdata(notestitle,notescontent,userid) values(%s,%s,%s)',[title,notesContent,user_id[0]])
                    mydb.commit()
                    cursor.close()
                else:
                    print(user_id)
                    flash('user not verifed')
                    return redirect(url_for('addnotes'))
            except Exception as e:
                print(e)
                flash('Counld not add notes')
                return redirect(url_for('addnotes'))
            else:
                flash('Notes added successfully')
        return render_template('AddNotes.html')
    else:
        flash('plas login to add notes')
        return redirect(url_for('login'))
@app.route('/viewallnotes')
def viewallnotes():
    if session.get('user'):
        try:
           cursor=mydb.cursor(buffered=True)
           cursor.execute('select userid from users where useremail=%s',[session.get('user')])
           user_id=cursor.fetchone()#(1,)
           if user_id:
            cursor.execute('select * from notesdata where userid=%s',[user_id[0]])
            notesdata=cursor.fetchall()#paste sql notesdata select values
        
           else:
            flash('could not verify user')
            return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash('Could not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            return render_template('ViewAllNotes.html',notesdata=notesdata)
    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
@app.route('/viewnotes/<nid>')
def viewnotes(nid):
    if session.get('user'):
        try:
           cursor=mydb.cursor(buffered=True)
           cursor.execute('select userid from users where useremail=%s',[session.get('user')])
           user_id=cursor.fetchone()#(1,)
           if user_id:
            cursor.execute('select * from notesdata where userid=%s and notesid=%s',[user_id[0],nid])
            notesdata=cursor.fetchone()#paste sql notesdata select values
           else:
            flash('counld not verify user')
            return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash('Counld not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewnotes.html',notesdata=notesdata)
    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
    
@app.route('/deletenotes/<nid>')
def deletenotes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()#(1,)
            if user_id:
                cursor.execute('delete from notesdata where userid=%s and notesid=%s',[user_id[0],nid])
                # notesdata=cursor.fetchone()#paste sql notesdata select values
                mydb.commit()#to save the database after the change
                cursor.close()#to close the cursor 
            
            else:
                flash('counld not verify user')
                return redirect(url_for('dashboard'))
        
        except Exception as e:
            print(e)
            flash('Could not delete note')
            return redirect(url_for('dashboard'))
        
        else:
            flash(' Note deleted succesfully')
            return redirect(url_for('viewallnotes'))
    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
# @app.route("/deletenotes/<nid>")
# def deletenotes(nid):
#     if session.get("user"):
#         try:
#             cursor=mydb.cursor(buffered=True)
#             cursor.execute("select user_id from users where user_email=%s",[session.get("user")])
#             user_id=cursor.fetchone()

#             if user_id:
#                 cursor.execute("delete from notesdata where user_id=%s and notes_id=%s",[user_id[0],nid])
#                 mydb.commit()
#                 cursor.close()

#             else:
#                 flash("Couldn't verify user")
#                 return redirect(url_for("dashboard")) 

#         except Exception as e:
#             print(e)
#             flash("Couldn't delete notes data")
#             return redirect(url_for("dashboard"))

#         else:
#             flash("Notes deleted successfully!!")
#             return redirect(url_for("viewallnotes"))
        
#     else:
#         flash("Please login to view notes data")
#         return redirect(url_for("login"))
@app.route('/updatenotes/<nid>',methods=['GET','POST'])
def updatenotes(nid):
    if session.get('user'):
        try:
           cursor=mydb.cursor(buffered=True)
           cursor.execute('select userid from users where useremail=%s',[session.get('user')])
           user_id=cursor.fetchone()#(1,)
           if user_id:
            cursor.execute('select * from notesdata where userid=%s and notesid=%s',[user_id[0],nid])
            notesdata=cursor.fetchone() # used to fetch all the records and in the form of list[]
                #  i.e, [(1,"python","programming",1,"2026-1-23 16.07")] , [(2,"MySQL","declarative language",1,"2026-1-23 16.07")]
           else:
            flash('counld not verify user')
            return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash('Counld not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
            if request.method=='POST':
                updated_title=request.form['title']
                updated_content=request.form['content']
                try:
                    cursor.execute('update notesdata set notestitle=%s ,notescontent=%s where notesid=%s and userid=%s',[updated_title,updated_content,nid,user_id[0]])
                    mydb.commit()
                    cursor.close()
                except Exception as e:
                    print(e)
                    flash('could not update notes data')
                    return redirect(url_for('updatenotes',nid=nid))
                else:
                    flash('notes updated succesfully')
                    return redirect(url_for('updatenotes',nid=nid))
            return render_template('Updatenotes.html',notesdata=notesdata)
        
    else:
        flash('pls login to update note')
        return redirect(url_for('login'))
# EXCEL SHEET DOWNLOADER
# make_response_from_array_ in flask
# import flask_excel as excel
# excel.init_excel(app)
# pip install flask_excel
# need to install __package__
# extra === pip install pyexcel-xlxs==0.6.0
# no html only return statement
@app.route('/getexceldata')
def getexceldata():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select userid from users where useremail=%s',[session.get('user')])
            user_id=cursor.fetchone()#(1,)
            if user_id: #we can fetch as sql
                cursor.execute('select * from notesdata where userid=%s',[user_id[0]])
                notesdata=cursor.fetchall()#need list of list
            else:
                flash('counld not verify user')
                return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash('Counld not fetch notes data')
            return redirect(url_for('dashboard'))
        else:
              #create colunm 
        #form a arry data
            array_data=[list(i) for i in notesdata]#array
            columns=['Notesid','Title','Content','Userid','Time']
            array_data.insert(0,columns)
            return excel.make_response_from_array(array_data,'xlsx',filename='notesdata')

    else:
        flash('pls login to view all notes')
        return redirect(url_for('login'))
    
# @app.route('/uploadfile',methods=['GET','POST'])
# def uploadfile():
#     if session.get('user'):# to get file we use python file hanlding open()
#         # to save we use the file 
#         fileobj=request.files['Filedata']#to get the file
#         filedata=fileobj.read()#to read the data
#         fname=fileobj.filename#to get the name and 
#         if request.method=='POST':
#             try:
#                 cursor=mydb.cursor(Buffered=True)
#                 cursor.exexute('select userid from users where useremail=%s',[session.get('user')])
#                 user_id=cursor.fetchone()
#                 cursor.exexute('select count(*) from filesdata where filename=%s',[fname])
#                 filecount=cursor.fetchone()
#                 if user_id:
#                     if filecount[0]==0:
#                         cursor.execute('insert into filedata(filename,filecontent,userid) value(%s,%s,%s)',[fname,filedata,user_id[0]])
#                         mydb.commit()
#                         cursor.close()
#                     else:
#                         flash('file already existed')
#                         return redirect(url_for('uploadfile'))
#                 else:
#                     flash('could not verfiy the user')
#                     return redirect(url_for('uploadfile'))
#             except Exception as e:
#                 print(e)
#                 flash('could not upload the file')
#                 return redirect(url_for('uploadfile'))
#         return render_template('uploadfile.html')
        
#     else:
#         flash('pls login upload a file')
#         return redirect(url_for('login'))
# For Upload File

@app.route("/uploadfile",methods=["GET","POSt"])
def uploadfile():
    if session.get("user"):
        if request.method=="POST":# to get file we use python file hanlding open()
            fileobj=request.files["Filedata"]#to get the file # to save we use the file 
            filedata=fileobj.read()#to read the data
            fname=fileobj.filename#to get the name and 
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute("select userid from users where useremail=%s",[session.get("user")])
                user_id=cursor.fetchone()
                cursor.execute("select count(*) from filesdata where filename=%s",[fname])
                filecount=cursor.fetchone()
                if user_id:
                    if filecount[0]==0:
                        cursor.execute("insert into filesdata(filename,filecontent,userid) values(%s,%s,%s)",[fname,filedata,user_id[0]])
                        mydb.commit()
                        cursor.close()
                    else:
                        flash("File already existed")
                        return redirect(url_for("uploadfile"))
                else:
                    flash("Couldn't verify user")            
                    return redirect(url_for("uploadfile"))
            except Exception as e:
                print(e)
                flash("Couldn't upload file")
                return redirect(url_for("uploadfile"))
            else:
                flash("File Uploaded Successfully!!")        

        return render_template("uploadfile.html")
    else:
        flash("Please login to upload a file")
        return redirect(url_for("login"))
@app.route('/viewallfiles')
def viewallfiles():
    if session.get('user'):
        try:
           cursor=mydb.cursor(buffered=True)
           cursor.execute('select userid from users where useremail=%s',[session.get('user')])
           user_id=cursor.fetchone()#(1,)
           if user_id:
            cursor.execute('select * from filesdata where userid=%s',[user_id[0]])
            filesdata=cursor.fetchall()#paste sql notesdata select values
        
           else:
            flash('could not verify user')
            return redirect(url_for('dashboard'))
        except Exception as e:
            print(e)
            flash('Could not fetch files data')
            return redirect(url_for('dashboard'))
        else:
            return render_template('ViewAllFiles.html',filesdata=filesdata)
    else:
        flash('pls login to view all files')
        return redirect(url_for('login'))
# For View All Files in Files

# @app.route("/viewallfiles")
# def viewallfiles():
#     if session.get("user"):
#         try:
#             cursor=mydb.cursor(buffered=True)
#             cursor.execute("select user_id from users where user_email=%s",[session.get("user")])
#             user_id=cursor.fetchone()

#             if user_id:
#                 cursor.execute("select * from filedata where user_id=%s",[user_id[0]])
#                 filesdata=cursor.fetchall()  # used to fetch all the records and in the form of list[]
#                 #  i.e, [(1,"python","programming",1,"2026-1-23 16.07")] , [(2,"MySQL","declarative language",1,"2026-1-23 16.07")]

#             else:
#                 flash("Couldn't verify user")
#                 return redirect(url_for("dashboard")) 

#         except Exception as e:
#             print(e)
#             flash("Couldn't fetch fies data")
#             return redirect(url_for("dashboard"))

#         else:
#             return render_template("View All Files.html",filesdata=filesdata)    
        
#     else:
#         flash("Please login to view all notes")
#         return redirect(url_for("login"))   

# for view file in Viel All Files

@app.route("/viewfile/<fid>")
def viewfile(fid):
    if session.get("user"):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute("select userid from users where useremail=%s",[session.get("user")])
            user_id=cursor.fetchone()

            if user_id:
                cursor.execute("select * from filesdata where userid=%s and fileid=%s",[user_id[0],fid])
                file_data=cursor.fetchone()  # used to fetch all the records and in the form of list[]
                #  i.e, [(1,"python","programming",1,"2026-1-23 16.07")] , [(2,"MySQL","declarative language",1,"2026-1-23 16.07")]

            else:
                flash("Couldn't verify user")
                return redirect(url_for("dashboard")) 

        except Exception as e:
            print(e)
            flash("Couldn't fetch files data")
            return redirect(url_for("dashboard"))

        else:
            byte_array=BytesIO(file_data[2])
            return send_file(byte_array,download_name=file_data[1],as_attachment=False)   # as_attach=false-> just view, true-> download
            
        
    else:
        flash("Please login to view file")
        return redirect(url_for("login"))    

        # for download file in Viel All Files

@app.route("/downloadfile/<fid>")
def downloadfile(fid):
    if session.get("user"):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute("select userid from users where useremail=%s",[session.get("user")])
            user_id=cursor.fetchone()

            if user_id:
                cursor.execute("select * from filesdata where userid=%s and fileid=%s",[user_id[0],fid])
                file_data=cursor.fetchone()  # used to fetch all the records and in the form of list[]
                #  i.e, [(1,"python","programming",1,"2026-1-23 16.07")] , [(2,"MySQL","declarative language",1,"2026-1-23 16.07")]

            else:
                flash("Couldn't verify user")
                return redirect(url_for("dashboard")) 

        except Exception as e:
            print(e)
            flash("Couldn't fetch files data")
            return redirect(url_for("dashboard"))

        else:
            byte_array=BytesIO(file_data[2])
            return send_file(byte_array,download_name=file_data[1],as_attachment=True)   # as_attach=false-> just view, true-> download
        
    else:
        flash("Please login to view file")
        return redirect(url_for("login"))    

# For DELETE in View All Files   # Delete

@app.route("/deletefile/<fid>")
def deletefile(fid):
    if session.get("user"):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute("select userid from users where useremail=%s",[session.get("user")])
            user_id=cursor.fetchone()

            if user_id:
                cursor.execute("delete from filesdata where userid=%s and fileid=%s",[user_id[0],fid])
                mydb.commit()
                cursor.close()

            else:
                flash("Couldn't verify user")
                return redirect(url_for("dashboard")) 

        except Exception as e:
            print(e)
            flash("Couldn't delete file data")
            return redirect(url_for("dashboard"))

        else:
            flash("File deleted successfully!!")
            return redirect(url_for("viewallnotes"))
        
    else:
        flash("Please login to delete file data")
        return redirect(url_for("login"))
    

# Search route

@app.route('/search',methods=['POST'])
def search():
    if session.get('user'):
        search_data=request.form["search_value"]
        strg=['A-Z0-9a-z']
        pattern=re.compile(f'^{strg}',re.IGNORECASE)
        if pattern.match(search_data):
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute("select userid from users where useremail=%s",[session.get("user")])
                user_id=cursor.fetchone()
                if user_id:
                    cursor.execute("select * from notesdata where userid=%s and notestitle like %s",[user_id[0],search_data+'%'])
                    # cursor.execute("select * from filesdata where userid=%s and filename like %s",[user_id[0],search_data+'%'])
                    search_result=cursor.fetchall()
                else:
                    flash("Couldn't verify user")
                    return redirect(url_for("dashboard")) 
            except Exception as e:
                print(e)
                flash("Couldn't search file data")
                return redirect(url_for("dashboard"))
            else:
                flash("File Searched successfully!!")
                return render_template("viewallnotes.html",notesdata=search_result)
        else:
            flash("invALID search")
            return redirect(url_for("login"))
    else:
        flash("Please login to delete file data")
        return redirect(url_for("login"))
    
@app.route('/logout')
def logout():
    if session.get('user'):
        session.pop('user')
        return redirect(url_for('login'))
    else:
        flash('pls login ')
        return render_template()
    #to deploy
if  __name__=='__main__':
    app.run()


# app.run(debug=True,use_reloader=True)

#pip list
#to add in git dependenceys
# pip freeze >requirements.txt
#to store mysql in git
# mysqldump -u root -p snm089 > " copy the path of the project\data.sql"
#password:admin
# push in git
# git init
# git add .
# git commit -m
# git branch -M
# git remote add orgin
# git push


# to push in Git
# git add .



# EC2
# Aws
# to deployment in we need debit card no rupuy and sbi car or sbi vissa  
# only master card and visa card 
# we can create many account with one card 
# go to aws and sign up with valid email
# verify
# new password
# choose free plan
# give contact info
# choose pay option credit and debit and pan details to verify
# 2 rupess will be cut and 
# After it successfully 
# personal use
# individual pan D0B
# upload pan card photo again
# 
# opens the dashboard(console home)
# nigix handles http
# gunicon ahndles all worker s and who opens and websites
# mysql database
# 
# type ec2 in secarh
# serverboard
#   



# to deploy the project live 
# we can deploy it in 24 before the interview in resume



# dashboard launch instance
#ubuntu is a free teir
# t3 micro means free
#click create key new pair .pem and RSA
# allow 3 in network
# launch instance

# view all instance



# to oprn ubuntu in cmd 
# to connect we use >ssh -i location path (namekey).pem ubuntu@PUBLIC_IP 
# yes 
# for sql new database path
#@ubunte  C:\Users\User\Desktop\snmprj>scp -i "C:\Users\User\Downloads\snm.pem" "C:\Users\User\Downloads\data.sql" ubuntu@13.48.42.41:/home/ubuntu/ 
# yes
# exit ctrl c

# in cmd local 
# scp -i "C:\Users\User\Downloads\snm.pem" "C:\Users\User\Downloads\data.sql" ubuntu@13.48.42.41:/home/ubuntu/ 
# yes