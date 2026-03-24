import numpy as np
from math import sqrt




def mod(lst):
    """
    Description:
        Calculates the magnitude of an inputted vector
    Parameters:
        lst:list
    Returns:
        magnitude: integer, The magnitude of an inputted vector
    """
    magnitude = 0
    initial_sum = 0
    for num in lst:
        initial_sum += num**2 #summing the squares of all the values in the list (vector)
    magnitude = sqrt(initial_sum) #magnitude of the vector = the square root of the sum of all the squares

    return magnitude

def cosine_similarity(list1, list2):#closer to 1 the better
    """
    Description:
        Calculates the cosine similarity between two vectors
    Parameters:
        list1:list
        list2:list
    Returns:
        similarity_value:float, The cosine similarity between two vectors rounded to 3 decimal places
    """
    dotted = np.dot(list1, list2) #calculates the dot product between the two vectors
    #calculate the magnitudes of the two vectors
    mod1 = mod(list1)
    mod2 = mod(list2)
    similarity_value = dotted/(mod1*mod2)#calculates the cosine similarity value

    return float(round(similarity_value, 3))#round it to 3 dp

