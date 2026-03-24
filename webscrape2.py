import requests
from bs4 import BeautifulSoup


def has_infobox_class(x):
    """
    Description:
        Checks if word "infobox" is in the inputted string
    Parameters:
        x:string
    Returns:
        Boolean values (True or False): True if the string "infobox" is in the inputted string and False if not in the inputted string
    """
    if x is None:
        return False

    if "infobox" in x:
        return True
    else:
        return False

def get_wiki_genres(url):
    """
    Description:
        Webscrapes the inputted wikipedia url for genre information in the infobox of the artist
    Parameters:
        url:string
    Returns:
        cleaned: list
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    } #giving wikipedia information about what is accessing the website to avoid the request being blocked

    response = requests.get(url, headers=headers) #requesting information from the wikipedia page


    soup = BeautifulSoup(response.text, "html.parser") #setting up the BeautifulSoup object

    infobox = soup.find("table", class_=has_infobox_class) #searches the parsed HTML for the first <table> element whose class attribute satisfies the has_infobox_class function.
                                                           #i.e searches for the first table tag with a class containing the word "infobox" in it
    genres = []

    if not infobox:
        return genres #if an infobox cannot be found return a blank list for the artist genres

    for row in infobox.find_all("tr"): #searches through all the <tr> tags
        th = row.find("th") #looks through the <th> tag for each <tr>
        if th and th.get_text(strip=True).lower() in ("genre", "genres"):
            td = row.find("td")#if the <th> tag contains the word genre or genres, look at the <td> tag
            if td:
                for g in td.stripped_strings:
                    genres.append(g.strip()) #if there is a <td> tag, add the contents of the tag to the list genres. The strings in <td> are stripped in case they are links.

            break


    cleaned = []
    for value in genres:
        if not(value.isdigit()) and not(value in ['[', ']']) :
            cleaned.append(value.lower()) #after testing some genres returned contained some empty lists, so removing this from the results
    return cleaned

#print(get_wiki_genres("https://en.wikipedia.org/wiki/Justin_Bieber"))
