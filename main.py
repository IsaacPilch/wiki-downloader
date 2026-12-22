import requests,re,os,time
import html as Html
from dotenv import load_dotenv

from bs4 import BeautifulSoup

start_time = time.time()
load_dotenv(override=True)



if(not os.path.isfile("./.env")):
    print("\033[0;31mno .env file detected! \na new .env file has been automatically created. \nplease look at it and follow the instructions. \033[0m")
    with open("./.env","w") as envFile:
        envFile.write("""#as per wikipedia policy, all bot requests must specify the operator's name and a way to contact them
#(https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy)
NAME=
CONTACT_INFO=

#specify a path to a folder where the articles will be saved 
ARTICLES_PATH=
#should the program try to overwrite files with the same name as a file it plans to create? (True or False)
OVERWRITE_FILES= True
#should the program include the references and bibliography sections? (True or False)
INCLUDE_REFERENCES= False

#specifies the index in the list of links the program should start at 
STARTING_VALUE= 0 
#specifies the index in the list of links the program should end at (-1 means to go through the whole list)
ENDING_VALUE= -1""")
    exit()
elif(os.getenv("NAME") in ("",None) or os.getenv("CONTACT_INFO") in ("",None) or os.getenv("OVERWRITE_FILES") in ("",None)
      or os.getenv("INCLUDE_REFERENCES") in ("",None) or os.getenv("STARTING_VALUE") in ("",None) or os.getenv("ENDING_VALUE") in ("",None) or os.getenv("ARTICLES_PATH") in ("",None)):
    #print("as per wikipedia policy, all bot requests must specify the operator's name and a way to contact them \n(https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy)")
    #print("to avoid getting asked about this every time, make a .env file in this directory with these lines:\nNAME=name here\nCONTACT=contact info here\n")
    print("\033[0;31ma required environment variable was not detected!\nplease look at the .env file and follow the instructions. \033[0m")
    exit()

replace_files_during_creation = os.getenv("OVERWRITE_FILES")=="True"
include_references = os.getenv("INCLUDE_REFERENCES")=="True"
starting_value = int(os.getenv("STARTING_VALUE"))
ending_value = int(os.getenv("ENDING_VALUE"))
articles_folder_location=os.path.join(os.getenv("ARTICLES_PATH"),"articles")

headers = {'User-Agent': f'downloaderbot-{os.getenv("NAME")}/1.0 ({os.getenv("CONTACT_INFO")})'}


def make_links():
    """generates a links file from the list of vital articles"""
    textOfSite=requests.get("https://en.wikipedia.org/wiki/Wikipedia:Vital_articles/List_of_all_articles",headers=headers).text
    with open("links.txt","w",encoding="utf-8") as linksFile: 
        linksList=re.findall(r'rel="mw:WikiLink" href=".+?"',textOfSite)
        for i in range(4,len(linksList)):
            linksFile.write(Html.unescape(linksList[i][24:-1]+"\n"))
            print("finding links - "+str(i))
# this code won't work properly on any other pages
# if you want to download different links you'll need to make the links file yourself


def trim_using_bs4(linkSoup):
                for tags_to_delete in linkSoup.find_all(["link","video"]):
                    tags_to_delete.decompose()

                for tags_to_unwrap in linkSoup.find_all(["section","meta","span","cite"]):
                    tags_to_unwrap.unwrap()

                for tags_to_delete_by_class in linkSoup.find_all(class_=["mw-empty-elt","noprint","side-box"]):
                    tags_to_delete_by_class.decompose()

                for tags_to_unwrap_by_class in linkSoup.find_all(class_=["mw-heading"]):
                    tags_to_unwrap_by_class.unwrap()

                attributes_to_delete = ["title","role","rel","typeof","about","aria-labelledby","data-mw-footnote-number","data-mw-group","mw-editsection","src","resource","srcset","data-file-height","data-file-type","data-file-width","decoding","height","width","loading"]
                for attribute in attributes_to_delete:
                    for el in linkSoup.find_all(attrs={attribute:True}):
                        el.attrs.pop(attribute)
                       
                #removes ids everywhere (except for citations so they still work)
                for el in linkSoup.find_all(id=True):
                   if(el.name !="sup" and (el.name !="li" or not re.match("cite_",el["id"])) and not re.match(r"h[1-6]",el.name)):
                        el.attrs.pop("id")

                classes_to_delete = ["mw-ref","navigation-not-searchable","mw-selflink", "selflink","mw-redirect","external", "text","mw-file-description","mw-selflink-fragment","plainlist","extiw","mw-default-size","mw-halign-right","mw-halign-left","thumbcaption","mw-file-element","nomobile","nowraplinks", "mw-collapsible", "mw-collapsed"]
                for class_ in classes_to_delete:
                    for el in linkSoup.find_all(class_=class_):
                        el["class"].pop(el["class"].index(class_))
                
                return linkSoup



def build_articles(startingValue):
    """takes an existing list of links and makes pages from each one"""
    with open("links.txt","r",encoding="utf-8") as linksFile:
        #reads & sanitizes links from the links file
        linksList=linksFile.readlines()
        for i in range(startingValue,len(linksList)):
            linksList[i]=linksList[i].strip()[:30]+re.sub(r":","%3A",re.sub(r"/",r"%2F",linksList[i].strip()[30:]))
            
        #main loop; fetches the article, makes the file, and trims/fixes up the contents
        for i in range(startingValue,len(linksList)):
            link=linksList[i]
            #make a directory for the starting letter if needed
            if(not os.path.isdir(os.path.join(articles_folder_location,link[30:31]))):
                os.mkdir(os.path.join(articles_folder_location,link[30:31]))

            if(replace_files_during_creation or not os.path.isfile((os.path.join(articles_folder_location,link[30:31],link[30:]+".html")))):
                print(str(i)+": "+link.strip())
                with open(os.path.join(articles_folder_location,link[30:31],link[30:]+".html"),"w",encoding="utf-8") as currentLink:
                    rawCurrentLink=requests.get(link.strip(),headers=headers).text #initial text from the page
                    
                    linkSoup=BeautifulSoup(rawCurrentLink, "html.parser")

                    #writing the header
                    currentLink.write('<!DOCTYPE html>\n<link rel="stylesheet" href="~common.css">\n')

                    #extracting, preparing, and writing the table of contents
                    try:
                        tocSoup=linkSoup.find(id="mw-panel-toc-list") 
                        tocSoup=tocSoup.find_all("a",class_="vector-toc-link")[1:]
                        for section in tocSoup:
                            currentLink.write(re.sub(r'<a.*?(href=.*?)>\n<div class="vector-toc-text">\n<span class="vector-toc-numb">(.*)<.*?\n<span>(.*?)<.*\n.*\n.*',r'<a class="wl" \g<1>>\g<2> - \g<3></a>&#9;',str(section))+"\n")
                        currentLink.write("<br><br><h1>"+link[30:]+"<hr></h1><br>")
                    except:
                        currentLink.write("(This article has no table of contents!)")

                    #taking only the content part of the page 
                    linkSoup=linkSoup.find("div",{"id":"mw-content-text"}) 


                    if(not include_references):
                        try:
                            linkSoup.find(attrs={"aria-labelledby":"References"}).decompose()
                        except: 
                            pass
                        try:
                            linkSoup.find(attrs={"aria-labelledby":"Bibliography"}).decompose()
                        except: 
                            pass
                        for el in linkSoup.find_all("sup"):
                            try:
                                if("reference" in el["class"]):
                                    el.decompose()
                            except:
                                pass
                    
                    #removing unneeded tags, classes etc.
                    linkSoup=trim_using_bs4(linkSoup) 

                    #making valid links appear differently
                    for el in linkSoup.find_all("a"):
                        try:
                            if(el["href"].strip() in linksList or "cite_" in el["href"]):
                                el["class"]="wl"
                                if(el["href"].strip() in linksList):
                                    el["href"]=el["href"][30:]+".html"
                        except: pass

                    #regex replacements & trimming
                    linkRegex=str(linkSoup)
                    comments=re.compile(r'<!--(.|\n)*?-->',re.MULTILINE)
                    linkRegex=comments.sub("",linkRegex)
                    linkRegex=re.sub(r'\[\<.*?action=edit.*?\>\]',"",linkRegex)
                    linkRegex=re.sub(r'class=""',"",linkRegex)

                    currentLink.write(str(linkRegex))
            else:
                print(str(i))

            if(i>=ending_value and ending_value!=-1):
                    break

    print(f"time elapsed: {round(time.time() - start_time,2)}s")






if(not os.path.isdir(articles_folder_location)):
    os.mkdir(articles_folder_location)
    print("articles folder made")
else:
    print("articles folder exists")

if(not os.path.isfile(os.path.join(articles_folder_location,"~common.css"))):
    with open(os.path.join(articles_folder_location,"~common.css"),"w") as cssFile:
            cssFile.write(r"""img, .thumbimage{height: fit-content; max-height: 100px; width:100%;} table, figure, .thumbinner{border: 1px solid black;} figure{max-width: fit-content; width: 20%;} a{color: darkred; text-decoration: none;} a:hover{text-decoration: underline;} a:link.wl,a:visited.wl {color: revert;}""")
    print("css file made")
else:
    print("css file exists")


if (not os.path.isfile("links.txt")):
    if(input("\033[0;33mno links.txt file exists in this directory. generate a links file from wikipedia's list of vital articles? (y/n) \033[0m").strip()=="y"):
        make_links()
    print("links file made ")
else:
    print("links file exists")
       
try:
    print("\nbuilding articles...")
    build_articles(starting_value)
except KeyboardInterrupt:
        print(f"keyboard interrupt - time elapsed: {round(time.time() - start_time,2)}s")