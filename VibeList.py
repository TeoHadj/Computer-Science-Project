import spotipy
from spotipy.oauth2 import SpotifyOAuth, SpotifyClientCredentials
import time
import json
from webscrape2 import get_wiki_genres
from database import populate_database, reset_database
from queries import get_all_artists, get_all_genres, get_song_with_artist, get_song_with_genre, get_song_with_year, genre_count, artist_count, genre_count_with_artist_name
import tkinter as tk
from tkinter import font
from Add_playlist import add_playlist
from sqlalchemy.orm import Session
from database import engine
from recommendations import cosine_similarity
import math
#from all_track_holder import all_tracks_without_auth
to_try = ["", "_(singer)", "_(musician)", "_(DJ)", "_(band)", "_(British_band)"] #A list of all the possible path endings of the wikipedia pages of an artist

CLIENT_ID = '04df9df5cd8e400483dc0cfbce4dcd66' # client ID, secret and redirect URI for using the Spotify API. If another person (other than me) wants their
                                                #Spotify account accessed, they will need to put their id and secret in the code
CLIENT_SECRET = '202662453275474f801833a07e418586'
REDIRECT_URI = 'http://127.0.0.1:8000/callback'


test = input("Login to spotify (1) or use set music data (2): ") #ask user whether they want to login to Spotify or use saved data
while test not in ["1", "2"]:
    test = input("Please enter (1) for Spotify login or (2) for set music data: ") # validate input - make sure its 1 or 2

if test == "1":
    sp_oauth = SpotifyOAuth(client_id=CLIENT_ID, client_secret=CLIENT_SECRET, redirect_uri=REDIRECT_URI, scope="user-library-read user-top-read")
    # Set up the SpotifyOAuth object for authentication using user information.
    #The scope allows the program to read from the user's Spotify account


    sp = spotipy.Spotify(auth_manager=sp_oauth) # instance of the Spotify class allowing the program to make authorised requests to the Spotify API

    user = sp.current_user() # API requests information about the current user from Spotify
    print(f"Authorised as: {user['display_name']}")


    offset = 0 # starting point in the list of tracks in Spotify
    limit = 50 # How many tracks are retrieved per API request
    all_tracks = []

    while True:

        results = sp.current_user_saved_tracks(limit=limit, offset=offset) # paginates through and returns the user's liked songs 50 songs at a time
        all_tracks.extend(results['items']) # adds the results of each pagination to the list all_tracks


        if len(results['items']) < limit: # stops paginating when the whole playlist has been returned
            break


        offset += limit # changing the starting point for the next pagination
    with open("saved_tracks.json", "w") as f:
        json.dump(all_tracks, f) #writing the results to a file so the user's Spotify information can be accessed without logging in

else:
    with open("saved_tracks.json", "r") as f:
        all_tracks = json.load(f) # read the information from the file if the user doesn't want to log in

    auth_manager = SpotifyClientCredentials(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET #this instance allows the program to allow public Spotify data without requiring a login
    )

    sp = spotipy.Spotify(auth_manager=auth_manager)


#iterate through all_tracks and add the ids of each song to the list song_ids

song_ids = []
for item in all_tracks:
    track = item['track']
    track_id = track['id']
    song_ids.append(track_id)

#iterate through all_tracks and add the name of each song to the list song_names
song_names = []
for item in all_tracks:
    track = item['track']
    track_name = track['name']
    song_names.append(track_name)


#iterate through all_tracks and add the name of each artist of each song to the 2D list song_artists as a sub list
song_artists = []

for item in all_tracks:
    track = item['track']
    temp_names = []
    for artist in track['artists']:
        temp_names.append(artist['name'])
    song_artists.append(temp_names)

#iterate through all_tracks and add the duration of each song to the list song_duration
song_duration = []
for item in all_tracks:
    track = item['track']
    temp_duration = track['duration_ms']//1000
    song_duration.append(temp_duration)


#iterate through all_tracks and add the release date of each song to the list song_release_dates
song_release_dates = []
for item in all_tracks:
    track = item['track']
    song_release_dates.append(track['album']['release_date'])

#iterate through all_tracks and add the album name of each song to the list song_albums

song_albums = []
for item in all_tracks:
    track = item['track']
    song_albums.append(track['album']['name'])


#iterate through all_tracks and add the id of each artist of each song to the list artist_ids

artist_ids = []
for item in all_tracks:
    track = item['track']
    for artist in track['artists']:
        artist_ids.append(artist['id'])

# Remove duplicates from artist_ids
artist_ids = list(set(artist_ids))

# Fetch artist info in batches of up to 50
artist_genre_map = {}
batch_size = 50
for i in range(0, len(artist_ids), batch_size):
    batch = artist_ids[i:i + batch_size] #batch of 50 artist ids from artist_ids
    artist_results = sp.artists(batch)#returns information from Spotify about each artist in the batch
    for artist in artist_results['artists']:
        artist_genre_map[artist['id']] = artist.get('genres', []) #pairs each artist id with their genre tags on Spotify in the dictionary artist_genre_map



    time.sleep(0.2)  # slight pause to not overload the API and make too many requests

# Now map genres back to each song
song_genres = []
missing_artist_names = []
for item in all_tracks: #iterates through each track in all_tracks and returns the information about each track on Spotify
    track = item['track']
    track_genres = []
    for artist in track['artists']: #iterates through each artist name for each track
        track_genres.extend(artist_genre_map.get(artist['id'], [])) #the genre tags on Spotify of each artist of a song are temporarily stored in track_genres
    song_genres.append(list(set(track_genres)))#genre information for each song added to song_genres, with no repeating genres for each song (in case multiple artists
                                                    #of the same song have the same genre tags). The index of the song in all the lists matches with the index used
                                                    #for the same song in song_genres because song_genres is appended to by iterating through all_tracks in the same way
                                                    #all the other lists were created


for index in range(len(song_genres)):
    if not song_genres[index]:#iterating through the song_genre list and searching for empty spaces
        missing_artist_names.append([song_artists[index], index])#if an empty space is found, the name of the artist that has no genre tags, and the index in the list
try:                                                            #that the empty space is found is added to the 2D list missing_artist_names

    missing_artist_genres = [[] for i in range(30)] # creating an empty list to hold the results of webscraping for missing genres.

    print("WEBSCRAPING GENRES FOR SONGS THAT SPOTIFY DOESN'T PROVIDE GENRE INFORMATION FOR")
    for i in range(30):

        Found = False
        time.sleep(0.3) # pause between each webscrape to not get blocked for causing too much traffic on wikipedia
        while not Found:
            print(f"{round(((i+1)/30)*100, 2)}% of the way there") #print what percent of the 30 webscrapes for artists without genre information has been done
            artist = missing_artist_names[i][0][0] #temporarily store the name of an artist that Spotify doesn't provide genre information for


            page_title = artist.replace(" ", "_") #getting rid of spaces in the artist name and replacing it with underscores to match wikipedia urls

            for ending in to_try:
                url = f"https://en.wikipedia.org/wiki/{page_title}" #initial wikipedia url to try scraping
                url += ending #adds a different potential path on each iteration if the previous ones tried were unsuccessful
                genres = get_wiki_genres(url) #attempts to webscrape the wikipedia artist page for genre information

                if len(genres) > 0:
                    missing_artist_genres[i] = genres
                    Found = True
                    break #if the scrape was successful, add the genre information to the missing_artist_genre list in the same index as the artist name appears in missing_artist_names

            if not missing_artist_genres[i]:
                    for ending in to_try:
                        url = f"https://en.wikipedia.org/wiki/{page_title.title()}" #if the first scrape was unsuccessful, try titling the name of the artist as some wikipedia pathways
                                                                                    #use artist names in a different format to how they appear on Spotify
                        url += ending#try each ending for the titled form of the artist name
                        genres = get_wiki_genres(url)
                        if len(genres) > 0:
                            missing_artist_genres[i] = genres
                            Found = True
                            break

            if not missing_artist_genres[i]: #If all scraping attempts are unsuccessful, leave the relevant index of missing_artist_genres blank
                missing_artist_genres[i] = []
                Found = True
                break



    for i in range(30):
        insert_index = missing_artist_names[i][1] # temporarily holds the relevant index of the empty space in song_genres for each artist
        song_genres[insert_index] = missing_artist_genres[i] #adds the genre information scraped to song_genres
except:
    print("Webscrape failed") #When on school wifi, the firewall often blocked webscraping attempts so this except stops the program from crashing


reset_database()#clear the database on each program run
populate_database(song_names, song_artists, song_duration, song_release_dates, song_albums, song_genres, song_ids)
genreOptions = sorted(get_all_genres()) #stores all the genre names in the Genre table in alphabetical order
artistOptions = sorted(get_all_artists())#all the artist names in the Artist table in alphabetical order

yearOptions = []
for date in song_release_dates:
    if date[:4] not in yearOptions:
        yearOptions.append(date[:4])
yearOptions = sorted(yearOptions)#stores the year of release of each song in numerical order
optionsGlobal = ["By Genre", "By Year Released", "By Artist"] # stores the options displayed in the GUI for ways to sort the user's music


genre_percentages = {}
no_songs = len(song_names)#stores the number of songs in the user’s liked songs playlist
with Session(engine) as session:
    for genre in genreOptions:
        no_genre = genre_count(session, genre) #stores the number of songs of a specific genre in the user’s account
        genre_percentages[genre] = no_genre/no_songs #Stores the genre name as the key and the percentage of songs in the user’s account of that genre as the value


artist_percentages = {}
with Session(engine) as session:
    for artist in artistOptions:
        no_artist = artist_count(session, artist) #Temporarily stores the number of songs by a specific artist in the user’s account
        artist_percentages[artist] = no_artist/no_songs #Stores the artist's name as the key and the percentage of songs in the user’s account by that artist as the value
top_10_genres = sorted(genre_percentages, key = genre_percentages.get, reverse = True)[:10] #Sorted list that stores the 10 genres with the highest percentages for the proportion of the user’s account made up by that genre
top_10_artists = sorted(artist_percentages, key = artist_percentages.get, reverse = True)[:10]#Sorted list that stores the 10 artists with the highest percentages for the proportion of the user’s account made up by that artist

artist_cosine_match = {}
with Session(engine) as session:
    for artist in top_10_artists:
        artist_genre_percentages = {} #Stores the proportion of an artist’s music made up by a specific genre with genre name as the key and the proportion as the value
        for genre in genreOptions:
            temp_no_artist = artist_count(session, artist)#Temporarily stores the number of songs by a specific artist in the user’s account
            no_specific_genre_for_artist = genre_count_with_artist_name(session, genre, artist)#Stores the number of songs in the user’s account by a specific artist of a specific genre
            artist_genre_percentages[genre] = no_specific_genre_for_artist/temp_no_artist

        artist_cosine_match[artist] = cosine_similarity(list(artist_genre_percentages.values()), list(genre_percentages.values()))#Stores the cosine similarity value for each artist where artist name is the key and the similarity value is the value

top5_artists = sorted(artist_cosine_match, key = artist_cosine_match.get, reverse = True)[:5]#Stores the names of the artists with the 5 highest cosine similarity scores

songsUse = [] #Stores strings containing information (name, artists and album name) for each song
for i in range(len(song_names)): #adding information for each song to songsUse
    songsUse.append({
        "name": song_names[i],
        "artists": song_artists[i],
        "album": song_albums[i]
    })


top5_songs = {} #Holds an artist name as the key and their top 20 tracks on Spotify as a value
def get_artist_id(name):
    """
    Description:
        Returns the spotify ID of an artist when their name is inputted
    Parameters:
        name (str): The name of the artist
    Returns:
        Spotify ID of the artist inputted
    """
    result = sp.search(f"artist:{name}", type="artist", limit=1)#method of the Spotify API class that retuns artist information on Spotify when the name is inputted as an argument
    return result["artists"]["items"][0]["id"]

for artist in top5_artists:
    artist_id = get_artist_id(artist) #Temporarily stores the artist ID of a chosen artist
    top_tracks = sp.artist_top_tracks(artist_id, "US") #Stores the top 20 tracks on Spotify of a chosen artist by calling the API method artist_top_tracks()
    top5_songs[artist] = top_tracks["tracks"] #Holds the top 5 artist names keys and their top 20 tracks on Spotify as values
recommended_songs = []
for artist in top5_artists:
    for track in top5_songs[artist]:
        if track['name'] not in song_names:
            recommended_songs.append([track['name'], track['artists'][0]['name'], track['popularity']])#adds the track information to recommended_songs of top 20 songs in the top 5 artists profiles that aren't in the user's account

class Menu(tk.Frame):
    """
    Description:
        Displays the menu window and handles user interaction
    Attributes:
        title_font
        box_font
        title_label
        box_container
        view_button
        sort_button
        recommend_button
    """
    def __init__(self, parent):
        super().__init__(parent) #setup
        self.pack(fill=tk.BOTH, expand=True)

        self.configure(bg="light blue")


        self.title_font = font.Font(family="Helvetica", size=36, weight="bold")
        self.box_font = font.Font(family="Helvetica", size=30, weight="bold")


        self.title_label = tk.Label(self, text="VibeList", font=self.title_font, bg="light blue", fg="white")
        self.title_label.pack(pady=30)

        self.box_container = tk.Frame(self, bg="light blue")
        self.box_container.pack(fill=tk.BOTH, expand=True, padx=40, pady=40)

        self.box_container.columnconfigure((0, 1, 2), weight=1)
        self.box_container.rowconfigure(0, weight=1)


        self.view_button = tk.Button(self.box_container, text="View Music", font=self.box_font, command=self.music_view, bg="#F7F7F2", fg="black", relief="flat")

        self.sort_button = tk.Button(self.box_container, text="Sort Music", font=self.box_font, command=self.window_one, bg="#F7F7F2", fg="black", relief="flat")

        self.recommend_button = tk.Button(self.box_container,text="Recommend Music",font=self.box_font,command=self.recommend_view,bg="#F7F7F2",fg="black",relief="flat")


        self.view_button.grid(row=0, column=0, sticky="nsew", padx=15)
        self.sort_button.grid(row=0, column=1, sticky="nsew", padx=15)
        self.recommend_button.grid(row=0, column=2, sticky="nsew", padx=15)

    def window_one(self):
        """
        Description:
            When the Sort Music button is pressed, this function is called and it destroys the menu window and creates the Sort Music window
        """
        self.destroy()
        Music_Sort(self.master)

    def music_view(self):
        """
        Description:
            When the View Music button is pressed, this function is called and it destroys the menu window and creates the View Music window
        """
        self.destroy()
        Music_View(self.master)

    def recommend_view(self):
        """
        Description:
            When the Recommend Music button is pressed, this function is called and it destroys the menu window and creates the Recommend Music window
        """
        self.destroy()
        Recommend_View(self.master)


class Music_Sort(tk.Frame):
    """
    Description:
        Displays the music sort window and handles user interaction
    """
    def __init__(self, parent, options = optionsGlobal):
        super().__init__(parent) #setup
        self.pack(fill=tk.BOTH, expand=True)
        self.configure(bg="light blue")
        self.playlist_button_state = False
        self.lookup = {}
        self.options = options
        self.playlist = []
        self.value_inside_menu = tk.StringVar()
        self.value_in_year_menu = tk.StringVar()
        self.value_in_year_menu.set("Select Year")
        self.value_inside_menu.set("Select How You Want Music to be Sorted")
        self.title_label = tk.Label(self, text="Sort Music", font=("Helvetica", 24), bg = "light blue")
        self.menu_button = tk.Button(self, text="Menu", command=self.menu)
        self.options = tk.OptionMenu(self, self.value_inside_menu, *self.options)
        self.genre_menu = tk.Listbox(self, selectmode=tk.MULTIPLE, height=15, bg = "light blue")
        for genre in genreOptions:
            self.genre_menu.insert(tk.END, genre) #adding all the genre values in the Genre table to the genre menu which is displayed when the user wants to sort by genre
        self.year_menu = tk.OptionMenu(self, self.value_in_year_menu, *yearOptions)
        self.artist_menu = tk.Listbox(self, selectmode=tk.MULTIPLE, height=15, bg = "light blue")
        for artist in artistOptions:
            self.artist_menu.insert(tk.END, artist)#adding all the artist names in the Artist table to the artist menu which is displayed when the user wants to sort by artist
        self.title_label.pack(pady=20)
        self.menu_button.pack()
        self.options.pack()
        self.value_inside_menu.trace_add("write", self.check)
        self.value_in_year_menu.trace_add("write", self.display_year_match)
        self.genre_confirm_button = tk.Button(self, text = "Confirm Genres", command = self.confirm_genres)
        self.artist_confirm_button = tk.Button(self, text="Confirm Artists", command=self.confirm_artists)
        self.genre_match_menu = tk.Listbox(self, selectmode=tk.MULTIPLE, height=15, bg = "light blue")
        self.artist_match_menu = tk.Listbox(self, selectmode=tk.MULTIPLE, height=15, bg = "light blue")
        self.year_match_menu = tk.Listbox(self, selectmode=tk.MULTIPLE, height=15, bg = "light blue")
        self.add_to_playlist_button = tk.Button(self, text="Add songs to new playlist", command = self.add_to_playlist)
        self.view_playlist_button = tk.Button(self, text = "View New Playlist", command = self.view_playlist)
        self.view_playlist_button.pack()
        self.view_playlist_menu = tk.Listbox(self, selectmode=tk.MULTIPLE, height = 15, bg = "light blue")
        self.remove_from_playlist_button = tk.Button(self, text = "Remove song from playlist", command = self.remove_from_playlist)
        self.clear_playlist_button = tk.Button(self, text = "Clear playlist", command = self.clear_playlist)
        self.create_playlist_button = tk.Button(self, text = "Add Playlist to Spotify Account", command = self.create_playlist)
        self.value_inside_name_entry = tk.StringVar()
        self.playlist_name_entry = tk.Entry(self, textvariable = self.value_inside_name_entry)
        self.name_entry_label = tk.Label(self, text = "Enter name of playlist: ", bg = "light blue")
        self.pls_enter_name_label = tk.Label(self, text = "Please enter a name for the playlist", bg = "light blue")


    def check(self, *args):
        """
        Description:
           Displays the relevant options when the user selects how they want to sort their music by (by genre, year released, artist)
        Parameters:
            Value selected for how the user wants the music to be sorted
        """
        if self.value_inside_menu.get() == "By Genre":
            self.pls_enter_name_label.forget() #Remove unwanted buttons and entry boxes etc. which may have been displayed before
            self.clear_playlist_button.forget()
            self.name_entry_label.forget()
            self.playlist_name_entry.forget()
            self.remove_from_playlist_button.forget()
            self.create_playlist_button.forget()
            self.view_playlist_menu.forget()
            self.add_to_playlist_button.forget()
            self.artist_confirm_button.forget()
            self.year_menu.forget()
            self.artist_menu.forget()
            self.artist_match_menu.forget()
            self.year_match_menu.forget()
            self.genre_match_menu.forget()
            self.genre_menu.pack(side="left", fill="both", expand=True)#display genre menu
            self.genre_confirm_button.pack()

        elif self.value_inside_menu.get() == "By Year Released":
            self.pls_enter_name_label.forget()#Remove unwanted buttons and entry boxes etc. which may have been displayed before
            self.clear_playlist_button.forget()
            self.name_entry_label.forget()
            self.playlist_name_entry.forget()
            self.remove_from_playlist_button.forget()
            self.create_playlist_button.forget()
            self.view_playlist_menu.forget()
            self.add_to_playlist_button.forget()
            self.artist_match_menu.forget()
            self.year_match_menu.forget()
            self.genre_match_menu.forget()
            self.artist_confirm_button.forget()
            self.genre_confirm_button.forget()
            self.genre_menu.forget()
            self.artist_menu.forget()
            self.year_menu.pack() #display year menu

        else:
            self.pls_enter_name_label.forget() #Remove unwanted buttons and entry boxes etc. which may have been displayed before
            self.clear_playlist_button.forget()
            self.name_entry_label.forget()
            self.playlist_name_entry.forget()
            self.remove_from_playlist_button.forget()
            self.create_playlist_button.forget()
            self.view_playlist_menu.forget()
            self.add_to_playlist_button.forget()
            self.artist_match_menu.forget()
            self.year_match_menu.forget()
            self.genre_match_menu.forget()
            self.genre_confirm_button.forget()
            self.genre_menu.forget()
            self.year_menu.forget()
            self.artist_menu.pack(side="left", fill="both", expand=True)#display artist menu
            self.artist_confirm_button.pack()

    def confirm_genres(self):
        """
        Description:
            Removes the list of all the genres in the user’s account that they can select (genre menu) from the display, and calls the function that displays all the songs that match the genres they selected
        """
        selected_genres = [self.genre_menu.get(i) for i in self.genre_menu.curselection()]#gets what genres the user selected in genre menu
        self.genre_menu.forget()
        print(selected_genres)
        self.display_genre_match(selected_genres)#calls another function with the user's selected genres as an argument



    def confirm_artists(self):
        """
        Description:
            Removes the list of all the artists in the user’s account that they can select from the display (artist menu), and calls the function that displays all the songs that match the artists they selected
        """
        selected_artists = [self.artist_menu.get(i) for i in self.artist_menu.curselection()]#gets what artists the user selected in artist menu
        self.artist_menu.forget()
        print(selected_artists)
        self.display_artist_match(selected_artists)#calls another function with the user's selected artists as an argument

    def display_genre_match(self, selected_genres):
        """
        Description:
            Displays all the songs that match the genres they selected
        Parameters:
            selected_genres : The genres in the listbox the user selected to sort the music by
        """
        self.genre_confirm_button.forget()#removes confirm genre button from display
        genre_match = get_song_with_genre(selected_genres) #Stores the songs in the database matching the selected genres
        self.genre_match_menu.delete(0, tk.END)#removes any previous results that may have been displayed
        for index, [title, uri] in enumerate(genre_match):
            self.genre_match_menu.insert(tk.END, title) #inserts the songs that match the selected genres into the genre match menu listbox
            self.lookup[title] = uri #The lookup dictionary stores the song names as keys and their spotify ids as values to be used later in the GUI
        self.genre_match_menu.pack(fill = tk.BOTH, expand=True) #displays the genre match menu listbox when the confirm genres button is pressed
        self.add_to_playlist_button.pack() #displays the add to playlist button which the user can press after selecting the songs matching the genres they wanted to sort by which they want to add to a new playlist


    def display_artist_match(self, selected_artists):
        """
        Description:
            Displays all the songs that match the artists they selected
        Parameters:
            selected_artists: The artists in the listbox the user selected to sort the music by
        """
        self.artist_confirm_button.forget() #remove the artist confirm button once the user has pressed it
        artist_match = get_song_with_artist(selected_artists)#Stores the songs in the database matching the selected artists
        self.artist_match_menu.delete(0, tk.END)#removes any previous results that may have been displayed
        for index, [title, uri] in enumerate(artist_match):
            self.artist_match_menu.insert(tk.END, title)#inserts the songs that match the selected artists into the artist match menu listbox
            self.lookup[title] = uri#The lookup dictionary stores the song names as keys and their spotify ids as values to be used later in the GUI
        self.artist_match_menu.pack(fill=tk.BOTH, expand=True)#displays the artist match menu listbox when the confirm artists button is pressed
        self.add_to_playlist_button.pack()#displays the add to playlist button


    def display_year_match(self, *args):
        """
        Description:
            Displays all the songs released in the year selected
        Parameters:
            self.value_in_year_menu: Value selected from the option box for the year of release that the user wants their music to be sorted by
        """
        year_value = self.value_in_year_menu.get()#value selected from the option box
        year_match = get_song_with_year(year_value)#Stores the songs in the database matching the selected year of release
        self.year_match_menu.delete(0, tk.END)#removes any previous results that may have been displayed
        for index, [title, uri] in enumerate(year_match):
            self.year_match_menu.insert(tk.END, title)#inserts the songs that match the selected year of release into the year match menu listbox
            self.lookup[title] = uri#The lookup dictionary stores the song names as keys and their spotify ids as values to be used later in the GUI
        self.year_match_menu.pack(fill=tk.BOTH, expand=True)#displays the year match menu listbox
        self.add_to_playlist_button.pack()#displays the add to playlist button



    def add_to_playlist(self):
        """
        Description:
            Adds the selected matching songs from the user's sort to the list 'playlist' when the add to playlist button is pressed
        Returns:
            self.playlist: A list holding the song names of the songs that the user wants to have in their new playlist
        """
        #Understanding which window the user input comes from
        if self.value_inside_menu.get() == "By Genre":
            source = self.genre_match_menu
        elif self.value_inside_menu.get() == "By Artist":
            source = self.artist_match_menu
        else:
            source = self.year_match_menu

        selected = [source.get(i) for i in source.curselection()] #storing the songs the user has selected in the display
        for song in selected:
            if song not in self.playlist:
                self.playlist.append(song) #adding these songs to the list 'playlist'
        print("Playlist: ", self.playlist)#prints the amended playlist in the CLI
        return self.playlist


    def view_playlist(self):
        """
        Description:
            Displays the songs added to the class attribute 'playlist'
        """

        # Remove unwanted buttons and entry boxes etc. which may have been displayed before
        self.pls_enter_name_label.forget()
        self.playlist_name_entry.forget()
        self.name_entry_label.forget()
        self.add_to_playlist_button.forget()
        self.artist_match_menu.forget()
        self.year_match_menu.forget()
        self.genre_match_menu.forget()
        self.artist_confirm_button.forget()
        self.genre_confirm_button.forget()
        self.genre_menu.forget()
        self.artist_menu.forget()
        self.year_menu.forget()
        self.view_playlist_menu.delete(0, tk.END)#removes any previous results that may have been displayed
        self.value_inside_name_entry.set("")#sets the variable that holds the playlist name inputted by the user in the entry box self.playlist_name_entry to be empty
        for song in self.playlist:
            self.view_playlist_menu.insert(tk.END, song)#inserts the selected songs into the view playlist list box
        self.view_playlist_menu.pack(expand=True, fill=tk.BOTH)#displays the listbox containing all the songs the user added to their new playlist
        self.name_entry_label.pack(side = tk.LEFT, padx = (0,8))#displays text prompting the user to enter a playlist name
        self.playlist_name_entry.pack(side = tk.LEFT)#displays an entry box for the user to enter a playlist name
        self.create_playlist_button.pack(side = tk.RIGHT, padx = (0,8))#displays the create playlist button
        self.remove_from_playlist_button.pack()#displays the remove from playlist button
        self.clear_playlist_button.pack()#displays the clear playlist button


    def create_playlist(self):
        """
        Description:
            If the create playlist button is pressed, this method is called which adds the playlist the user created in the GUI to their Spotify account
        """
        if test == "1":
            if not(self.value_inside_name_entry.get() == ""): #checks if the user input for the playlist name is empty
                self.pls_enter_name_label.forget()
                self.playlist_name_entry.forget()
                self.name_entry_label.forget()
                self.name_entry_label.pack(side=tk.LEFT, padx=(0, 8))
                self.playlist_name_entry.pack(side=tk.LEFT)
                insertion_list = []
                for song in self.playlist:
                    insertion_list.append(self.lookup[song])#The add_playlist function works with song uris on Spotify not names, so the insertion list is created by accessing the uri's of each song in the lookup
                                                            #dictionary using the song names as keys
                add_playlist(CLIENT_ID, CLIENT_SECRET, REDIRECT_URI, self.value_inside_name_entry.get(), insertion_list)#adds the playlist in the GUI to the user's Spotify account with the name they selected
            else:#displays an error message if the input for playlist name is empty and prompts the user to input one
                self.name_entry_label.forget()
                self.playlist_name_entry.forget()
                self.pls_enter_name_label.pack(side=tk.LEFT, padx=(0, 8))
                self.playlist_name_entry.pack(side=tk.LEFT)
        else: #If the user is accessing the saved song information and have not logged in to Spotify, the program cannot add playlists to the user's account as it is not authorised to accesss the user's account
            print("Sorry cannot add playlist to account in this mode") #displays an error message in the CLI


    def remove_from_playlist(self):
        """
        Description:
            Removes the selected songs in the listbox displaying the user's new playlist from the attribute 'self.playlist'
        """
        source = self.view_playlist_menu
        selected = [source.get(i) for i in source.curselection()]#stores the selected songs in the listbox
        for song in selected:
            self.playlist.remove(song)#removes the songs from the list 'self.playlist'
        print(self.playlist)#displays the amended list in the CLI

    def clear_playlist(self):
        """
        Description:
            Clears the 'self.playlist' attribute, removing all the song names in the list
        """
        self.playlist.clear()



    def menu(self):
        """
        Description:
            Removes the Music Sort window from the display when the menu button is pressed and displays the menu window
        """
        self.destroy()
        Menu(self.master)





class Music_View(tk.Frame):
    """
    Description:
        Displays the Music View window which displays all the songs in the user's account
    Attributes:
        self.songs
        self.title_label
        self.menu_button
        self.scrollableframe
    """
    def __init__(self, parent, songs = songsUse):
        super().__init__(parent) #setup
        self.pack(fill=tk.BOTH, expand=True)
        self.configure(bg="light blue")

        self.songs = songs

        self.title_label = tk.Label(self, text="View Music", font=("Helvetica", 24)) #title of the window
        self.menu_button = tk.Button(self, text="Menu", command=self.menu)

        self.title_label.pack(pady=20)
        self.menu_button.pack()

        song_container = tk.Frame(self) #frame to display all the songs
        song_container.pack(fill=tk.BOTH, expand=True, padx = 10, pady = 10)
        canvas = tk.Canvas(song_container)#the canvas will be displayed inside the song_container frame
        scrollbar = tk.Scrollbar(song_container, orient="vertical", command = canvas.yview) #creates a vertical scrollbar inside song_container and links it to the canvas' vertical scrolling
        self.scrollableframe = tk.Frame(canvas)#creates a frame inside the canvas that will hold all scrollable content (songs)

        self.scrollableframe.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        ) #Updates the scrollable area of the canvas whenever the frame changes size, ensuring all content can be scrolled

        canvas.create_window((0, 0), window=self.scrollableframe, anchor="nw")#Places the scrollable frame inside the canvas in the top left corner
        canvas.configure(yscrollcommand=scrollbar.set)#Links the canvas scrolling to the scrollbar so the scrollbar updates when the canvas is scrolled

        canvas.pack(side="left", fill=tk.BOTH, expand=True)#Displays the canvas on the left side of the container and allows it to expand to fill available space
        scrollbar.pack(side="right", fill="y")#Displays the scrollbar on the right side and stretches it vertically

        #Binds the mouse wheel to the canvas so the user can scroll using the scroll wheel
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(-1 * (e.delta // 120), "units"))


        for song in self.songs:
            label = tk.Label(self.scrollableframe, text=f"{song['name']} – {', '.join(song['artists'])} ({song['album']})", anchor="w")
            label.pack(fill="x", padx=20, pady=2) #displays each song in the user's account in the scrollable frame

    def menu(self):
        """
        Description:
            Removes the Music View window from the display when the menu button is pressed and displays the menu window
        """
        self.destroy()
        Menu(self.master)


class Recommend_View(tk.Frame):
    """
    Description:
        Displays the top 10 genres and artists in the user's account, the top 5 artists that match the user's music taste,
        and recommended songs not in the user's account
    Attributes:
        self.title_label
        self.menu_button
        self.left_frame
        self.right_frame
        self.genre_title
        self.artist_title
        self.bottom_frame1
        self.bottom_frame2
        self.artist_match_title
        self.reco_title
    """
    def __init__(self, parent):
        super().__init__(parent) #setup
        self.pack(fill=tk.BOTH, expand=True)
        self.configure(bg="light blue")


        top_frame = tk.Frame(self, bg="light blue")
        top_frame.pack(fill=tk.X, pady=10)

        self.title_label = tk.Label(top_frame, text="Recommend Music", font=("Helvetica", 24), bg="light blue")
        self.title_label.pack()

        self.menu_button = tk.Button(top_frame, text="Menu", command=self.menu)
        self.menu_button.pack(pady=5)


        middle_frame = tk.Frame(self, bg="light blue")
        middle_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        self.left_frame = tk.Frame(middle_frame, bg="light blue")
        self.left_frame.pack(side=tk.LEFT, expand=True)

        self.right_frame = tk.Frame(middle_frame, bg="light blue")
        self.right_frame.pack(side=tk.RIGHT, expand=True)

        self.genre_title = tk.Label(self.left_frame, text="Top 10 Genres In Your Account:", font=("Helvetica", 15, "bold"), bg="light blue")
        self.genre_title.pack(pady=5)

        for genre in top_10_genres:
            label = tk.Label(self.left_frame, font=("Helvetica", 15), bg="light blue", text=f"{genre}: {round(genre_percentages[genre]*100,2)}%")#display top 10 genre names and percentage of account make up in the middle-left part of the screen
            label.pack()

        self.artist_title = tk.Label(self.right_frame, text="Top 10 Artists In Your Account:", font=("Helvetica", 15, "bold"), bg="light blue")
        self.artist_title.pack(pady=5)

        for artist in top_10_artists:
            label = tk.Label(self.right_frame, font=("Helvetica", 15), bg="light blue", text=f"{artist}: {round(artist_percentages[artist]*100,2)}%")#display top 10 artist names and percentage of account make up in the middle-right part of the screen
            label.pack()


        bottom_frame = tk.Frame(self, bg="light blue")
        bottom_frame.pack(fill=tk.BOTH, expand=True, pady=20)

        self.bottom_frame1 = tk.Frame(bottom_frame, bg="light blue")
        self.bottom_frame1.pack(side=tk.LEFT, expand=True)

        self.bottom_frame2 = tk.Frame(bottom_frame, bg="light blue")
        self.bottom_frame2.pack(side=tk.RIGHT, expand=True)

        self.artist_match_title = tk.Label(self.bottom_frame1, text="Top 5 artists that match your music taste:", font=("Helvetica", 15, "bold"), bg="light blue")
        self.artist_match_title.pack(pady=5)

        for artist in top5_artists:
            label = tk.Label(self.bottom_frame1, font=("Helvetica", 15), bg="light blue", text=f"{artist} matches your music taste by: {round(((math.pi/2 - math.acos(artist_cosine_match[artist])) / (math.pi/2)) * 100, 2)}%")#percentage calculation based on
                                                                                                                                                                                                                                #cosine similarity value - explained
                                                                                                                                                                                                                                #in design section
            label.pack()#display top 5 closest artists to user's genre taste in bottom left part of the screen, and their percentage match to the user

        self.reco_title = tk.Label(self.bottom_frame2, text="Recommended music:", font=("Helvetica", 15, "bold"), bg="light blue")
        self.reco_title.pack(pady=5)

        for song in recommended_songs:
            label = tk.Label(self.bottom_frame2, font=("Helvetica", 15), bg="light blue", text=f"Song name: {song[0]}, Artist: {song[1]}, Popularity (out of 100): {song[2]}")
            label.pack()#displays recommended music in the bottom-right of the screen

    def menu(self):
        """
        Description:
            Removes the Music View window from the display when the menu button is pressed and displays the menu window
        """
        self.destroy()
        Menu(self.master)


#display GUI until closed
root = tk.Tk()
root.title("VibeList")
root.geometry("1000x600")
root.minsize(800, 500)

Menu(root)


root.mainloop()