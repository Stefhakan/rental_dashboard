from app.models import Distances, Property


prop_results= [
    Property(
        neighborhood= "Alhambra",
        address= "88 S Garfield Ave",
        rent= 2800,
        bedrooms= 2,
        bathrooms= 2,
        sqft= 1000,
        cats_allowed= True,
        dogs_allowed= False,
        photo_url= None,
        listing_url= None,
        latitude= 34.093955,
        longitude= -118.124723,
        neighborhood_score= 74,
        amenities_score= 84,
        distances= Distances(
            stefan_work_minutes= 58,
            kim_work_minutes= 40,
            grocery_miles= 3,
            park_miles= 10,
        )
     ),
    Property(
        neighborhood= "Moorpark",
        address= "13747 Blue Ridge Way",
        rent= 4800,
        bedrooms= 1,
        bathrooms= 2,
        sqft= 1000,
        cats_allowed= False,
        dogs_allowed= False,
        photo_url= None,
        listing_url= None,
        latitude= 34.299191,
        longitude= -118.873237,
        neighborhood_score= 87,
        amenities_score= 79,
        distances= Distances(
            stefan_work_minutes= 103,
            kim_work_minutes= 65,
            grocery_miles= 3,
            park_miles= 10,
        )
    ),
    Property(
        neighborhood= "Pasadena",
        address= "650 E Green St",
        rent= 3200,
        bedrooms= 2,
        bathrooms= 2,
        sqft= 1007,
        cats_allowed= False,
        dogs_allowed= False,
        photo_url= None,
        listing_url= None,
        latitude= 34.14434,
        longitude= -118.137445,
        neighborhood_score= 97,
        amenities_score= 89,
        distances= Distances(
            stefan_work_minutes= 65,
            kim_work_minutes= 39,
            grocery_miles= 3,
            park_miles= 10,
        )
    ),
]
