import spotipy
from spotipy.oauth2 import SpotifyOAuth


def add_playlist(client_id, secret, uri, pname, song_list:list):
    """
    Description:
        Adds a list of songs to a user's Spotify account as a playlist
    Parameters:
        client_id:string
        secret:string
        uri:string
        pname:string
        song_list:list, This is a list of strings containing each song's Spotify uri
    """
    sp_oauth = SpotifyOAuth(client_id=client_id, client_secret=secret, redirect_uri=uri, scope="playlist-modify-public playlist-modify-private")
    # Set up the SpotifyOAuth object for authentication using user information.
    #The scope allows the program to modify the user's Spotify account

    sp = spotipy.Spotify(auth_manager=sp_oauth)# instance of the Spotify class allowing the program to make authorised requests to the Spotify API

    user_id = sp.current_user()["id"] #stores the user's id on Spotify

    playlist = sp.user_playlist_create(user = user_id, name = pname, public = True, description = "Created by VibeList")#creates a playlist on Spotify using inputted values
    playlist_id = playlist["id"] #stores the playlist's id on Spotify
    sp.playlist_add_items(playlist_id, song_list) #adds the playlist to the user's Spotify account

#add_playlist('04df9df5cd8e400483dc0cfbce4dcd66',
             # '202662453275474f801833a07e418586',
             # 'http://127.0.0.1:8000/callback',
             # "Test",
             # ["spotify:track:7GhIk7Il098yCjg4BQjzvb","spotify:track:3n3Ppam7vgaVa1iaRUc9Lp"])
