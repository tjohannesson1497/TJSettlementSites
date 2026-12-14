US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
    "Delaware", "District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois",
    "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland",
    "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana",
    "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
    "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania",
    "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah",
    "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
]

# Brands / products people commonly have claims against. Purely a convenience list.
POPULAR_TERMS = [
    "Apple", "iPhone", "Google", "Amazon", "Meta", "Facebook", "Instagram", "Microsoft",
    "Samsung", "Sony", "Netflix", "Spotify", "Uber", "Lyft", "DoorDash", "PayPal", "Venmo",
    "Visa", "Mastercard", "Chase", "Wells Fargo", "Bank of America", "Capital One",
    "Walmart", "Target", "Costco", "Home Depot", "Verizon", "AT&T", "T-Mobile", "Comcast",
    "Ford", "Toyota", "Honda", "Tesla", "Fitbit", "Ring", "Zoom", "Experian", "Equifax",
]

CATEGORIES = [
    "Tech & Electronics", "Banking & Finance", "Data Breach", "Food & Beverage",
    "Retail & Consumer Products", "Health & Personal Care", "Auto", "Telecom & Internet",
    "Travel & Entertainment", "Other",
]

CATEGORY_KEYWORDS = {
    "Data Breach": ["data breach", "data security", "cyberattack", "ransomware", "hack"],
    "Tech & Electronics": ["iphone", "apple", "google", "samsung", "microsoft", "app ",
                           "software", "laptop", "phone", "siri", "smart", "playstation",
                           "xbox", "echo", "alexa", "fitbit", "meta", "facebook"],
    "Banking & Finance": ["bank", "credit card", "visa", "mastercard", "atm", "loan",
                          "mortgage", "overdraft", "insurance", "paypal", "venmo",
                          "interchange", "investor", "securities", "fees"],
    "Food & Beverage": ["food", "snack", "beverage", "protein", "coffee", "drink", "candy",
                        "cereal", "pet food", "dog food", "restaurant"],
    "Health & Personal Care": ["supplement", "vitamin", "cosmetic", "shampoo", "sunscreen",
                               "drug", "medical", "hospital", "health", "skincare"],
    "Auto": ["vehicle", "ford", "toyota", "honda", "gm ", "chevrolet", "tesla", "engine",
             "tires", "recall"],
    "Telecom & Internet": ["verizon", "at&t", "t-mobile", "comcast", "internet", "wireless",
                           "robocall", "telephone"],
    "Travel & Entertainment": ["airline", "hotel", "ticket", "cruise", "streaming", "netflix",
                               "spotify", "concert", "ticketmaster"],
    "Retail & Consumer Products": ["walmart", "target", "amazon", "costco", "retail",
                                   "mattress", "furniture", "toy", "clothing", "product"],
}
