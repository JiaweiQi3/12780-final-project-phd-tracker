from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from tracker.models import Application, Contact, Program, ResearchArea, School

# Login for the demo admin account. This is sample data, not a real account.
DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo12345"

# The research areas that the professors are tagged with.
# All of them are parts of power grid optimization.
AREA_NAMES = [
    "Optimal power flow",
    "Unit commitment",
    "Electricity markets",
    "Renewable integration",
    "Energy storage",
    "Demand response",
    "Grid resilience",
    "Distribution grids",
]

# One entry for each school. An entry describes the school, one program
# there, the application to that program, and the first professor to
# contact (rank 1). The other professors are in MORE_PROFESSORS below.
#
# What is real: the schools and the departments. The schools are the top 20
# of the U.S. News Best Engineering Schools ranking (2026 edition), listed
# in ranking order.
#
# What is made up for the demo: the professors, the deadlines, the fees,
# and every status, date and note.
#
# "deadline_in_days" and the keys ending in "_days_ago" are counted from
# today, so the dashboard always has something coming up. A key that is
# left out means "this has not happened".
SAMPLE_ROWS = [
    {
        "school": "Massachusetts Institute of Technology", "abbr": "MIT",
        "city": "Cambridge", "state": "MA", "lat": 42.3601, "lon": -71.0942,
        "website": "https://www.mit.edu",
        "department": "Electrical Engineering and Computer Science",
        "department_abbr": "EECS",
        "degree": "PhD in Electrical Engineering and Computer Science",
        "deadline_in_days": -8, "tier": "reach", "fee": 90,
        "status": "submitted", "submitted_days_ago": 10,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "professor": "Elena Marchetti", "title": "Associate Professor",
        "areas": ["Optimal power flow", "Renewable integration"],
        "contact_status": "replied_yes",
        "approved_days_ago": 25, "sent_days_ago": 24, "replied_days_ago": 19,
        "contact_notes": "Suggested a video call in January.",
    },
    {
        "school": "Stanford University", "abbr": "Stanford",
        "city": "Stanford", "state": "CA", "lat": 37.4275, "lon": -122.1697,
        "website": "https://www.stanford.edu",
        "department": "Civil and Environmental Engineering",
        "department_abbr": "CEE",
        "degree": "PhD in Civil and Environmental Engineering",
        "deadline_in_days": -6, "tier": "reach", "fee": 125,
        "status": "submitted", "submitted_days_ago": 7,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "professor": "Theo Nakagawa", "title": "Professor",
        "areas": ["Distribution grids", "Demand response"],
        "contact_status": "sent",
        "approved_days_ago": 17, "sent_days_ago": 16,
    },
    {
        "school": "University of California, Berkeley", "abbr": "UC Berkeley",
        "city": "Berkeley", "state": "CA", "lat": 37.8719, "lon": -122.2585,
        "website": "https://www.berkeley.edu",
        "department": "Electrical Engineering and Computer Sciences",
        "department_abbr": "EECS",
        "degree": "PhD in Electrical Engineering and Computer Sciences",
        "deadline_in_days": 3, "tier": "reach", "fee": 135,
        "status": "applying",
        "sop": True, "cv": True, "letters": False, "transcript": True,
        "professor": "Amara Okonkwo", "title": "Assistant Professor",
        "areas": ["Optimal power flow", "Electricity markets"],
        "contact_status": "sent",
        "approved_days_ago": 11, "sent_days_ago": 10,
    },
    {
        "school": "Georgia Institute of Technology", "abbr": "Georgia Tech",
        "city": "Atlanta", "state": "GA", "lat": 33.7756, "lon": -84.3963,
        "website": "https://www.gatech.edu",
        "department": "Industrial and Systems Engineering",
        "department_abbr": "ISyE",
        "degree": "PhD in Operations Research",
        "deadline_in_days": 6, "tier": "reach", "fee": 75,
        "status": "applying",
        "sop": False, "cv": True, "letters": False, "transcript": True,
        "professor": "Julien Mercier", "title": "Professor",
        "areas": ["Unit commitment", "Optimal power flow"],
        "contact_status": "replied_yes",
        "approved_days_ago": 21, "sent_days_ago": 20, "replied_days_ago": 14,
        "contact_notes": "Asked for my CV and transcript.",
    },
    {
        "school": "Purdue University", "abbr": "Purdue",
        "city": "West Lafayette", "state": "IN", "lat": 40.4237, "lon": -86.9212,
        "website": "https://www.purdue.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 9, "tier": "match", "fee": 60,
        "status": "applying",
        "sop": True, "cv": True, "letters": True, "transcript": False,
        "professor": "Rebecca Thornwell", "title": "Associate Professor",
        "areas": ["Energy storage", "Electricity markets"],
        "contact_status": "drafted",
        "approved_days_ago": 1,
    },
    {
        "school": "California Institute of Technology", "abbr": "Caltech",
        "city": "Pasadena", "state": "CA", "lat": 34.1377, "lon": -118.1253,
        "website": "https://www.caltech.edu",
        "department": "Electrical Engineering",
        "department_abbr": "EE",
        "degree": "PhD in Electrical Engineering",
        "deadline_in_days": 12, "tier": "reach", "fee": 100,
        "status": "applying",
        "sop": False, "cv": True, "letters": False, "transcript": False,
        "professor": "Kenji Watabe", "title": "Professor",
        "areas": ["Optimal power flow", "Distribution grids"],
        "contact_status": "sent",
        "approved_days_ago": 6, "sent_days_ago": 5,
    },
    {
        "school": "University of Illinois Urbana-Champaign", "abbr": "UIUC",
        "city": "Urbana", "state": "IL", "lat": 40.1020, "lon": -88.2272,
        "website": "https://illinois.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 13, "tier": "match", "fee": 70,
        "status": "submitted", "submitted_days_ago": 2,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "professor": "Nadia Rahimi", "title": "Associate Professor",
        "areas": ["Electricity markets", "Unit commitment"],
        "contact_status": "replied_no",
        "approved_days_ago": 26, "sent_days_ago": 25, "replied_days_ago": 19,
        "contact_notes": "Not taking new students this year.",
    },
    {
        "school": "University of Texas at Austin", "abbr": "UT Austin",
        "city": "Austin", "state": "TX", "lat": 30.2849, "lon": -97.7341,
        "website": "https://www.utexas.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 17, "tier": "match", "fee": 65,
        "status": "applying",
        "sop": True, "cv": True, "letters": False, "transcript": False,
        "professor": "Caleb Whitaker", "title": "Professor",
        "areas": ["Electricity markets", "Renewable integration"],
        "contact_status": "sent",
        "approved_days_ago": 3, "sent_days_ago": 2,
    },
    {
        "school": "University of California, San Diego", "abbr": "UC San Diego",
        "city": "La Jolla", "state": "CA", "lat": 32.8801, "lon": -117.2340,
        "website": "https://ucsd.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical Engineering",
        "deadline_in_days": 20, "tier": "match", "fee": 135,
        "status": "researching",
        "sop": False, "cv": True, "letters": False, "transcript": False,
        "professor": "Isabela Monteiro", "title": "Assistant Professor",
        "areas": ["Renewable integration", "Energy storage"],
        "contact_status": "drafted",
        "approved_days_ago": 2,
    },
    {
        "school": "Carnegie Mellon University", "abbr": "CMU",
        "city": "Pittsburgh", "state": "PA", "lat": 40.4433, "lon": -79.9436,
        "website": "https://www.cmu.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 23, "tier": "match", "fee": 75,
        "status": "applying",
        "sop": True, "cv": True, "letters": False, "transcript": True,
        "professor": "Henrik Solberg", "title": "Associate Professor",
        "areas": ["Grid resilience", "Distribution grids"],
        "contact_status": "replied_yes",
        "approved_days_ago": 13, "sent_days_ago": 12, "replied_days_ago": 9,
        "contact_notes": "Happy to talk after I submit.",
    },
    {
        "school": "Cornell University", "abbr": "Cornell",
        "city": "Ithaca", "state": "NY", "lat": 42.4534, "lon": -76.4735,
        "website": "https://www.cornell.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 26, "tier": "match", "fee": 105,
        "status": "researching",
        "sop": False, "cv": True, "letters": False, "transcript": False,
        "professor": "Tomasz Wieczorek", "title": "Professor",
        "areas": ["Demand response", "Electricity markets"],
        "contact_status": "queued",
    },
    {
        "school": "University of Michigan", "abbr": "Michigan",
        "city": "Ann Arbor", "state": "MI", "lat": 42.2780, "lon": -83.7382,
        "website": "https://umich.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 27, "tier": "match", "fee": 75,
        "status": "researching",
        "sop": False, "cv": False, "letters": False, "transcript": False,
        "professor": "Priyanka Deshmukh", "title": "Associate Professor",
        "areas": ["Energy storage", "Demand response"],
        "contact_status": "queued",
    },
    {
        "school": "Johns Hopkins University", "abbr": "JHU",
        "city": "Baltimore", "state": "MD", "lat": 39.3299, "lon": -76.6205,
        "website": "https://www.jhu.edu",
        "department": "Civil and Systems Engineering",
        "department_abbr": "CaSE",
        "degree": "PhD in Civil and Systems Engineering",
        "deadline_in_days": 30, "tier": "match", "fee": 75,
        "status": "researching",
        "sop": False, "cv": True, "letters": False, "transcript": False,
        "professor": "Samuel Adeyemi", "title": "Professor",
        "areas": ["Grid resilience", "Unit commitment"],
        "contact_status": "queued",
    },
    {
        "school": "Texas A&M University", "abbr": "Texas A&M",
        "city": "College Station", "state": "TX", "lat": 30.6187, "lon": -96.3365,
        "website": "https://www.tamu.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical Engineering",
        "deadline_in_days": -24, "tier": "safety", "fee": 90,
        "status": "admitted", "submitted_days_ago": 40,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "application_notes": "Offer letter received.",
        "professor": "Laura Castellanos", "title": "Professor",
        "areas": ["Grid resilience", "Renewable integration"],
        "contact_status": "timed_out",
        "approved_days_ago": 46, "sent_days_ago": 45,
    },
    {
        "school": "University of California, Los Angeles", "abbr": "UCLA",
        "city": "Los Angeles", "state": "CA", "lat": 34.0689, "lon": -118.4452,
        "website": "https://www.ucla.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical and Computer Engineering",
        "deadline_in_days": 33, "tier": "match", "fee": 135,
        "status": "researching",
        "sop": False, "cv": False, "letters": False, "transcript": False,
        "professor": "Arjun Venkataraman", "title": "Assistant Professor",
        "areas": ["Demand response", "Distribution grids"],
        "contact_status": "queued",
    },
    {
        "school": "Northwestern University", "abbr": "Northwestern",
        "city": "Evanston", "state": "IL", "lat": 42.0565, "lon": -87.6753,
        "website": "https://www.northwestern.edu",
        "department": "Industrial Engineering and Management Sciences",
        "department_abbr": "IEMS",
        "degree": "PhD in Industrial Engineering and Management Sciences",
        "deadline_in_days": 21, "tier": "safety", "fee": 95,
        "status": "researching",
        "sop": False, "cv": True, "letters": False, "transcript": True,
        "professor": "Ingrid Halvorsen", "title": "Professor",
        "areas": ["Unit commitment", "Energy storage"],
        "contact_status": "drafted",
        "approved_days_ago": 3,
    },
    {
        "school": "University of Pennsylvania", "abbr": "Penn",
        "city": "Philadelphia", "state": "PA", "lat": 39.9522, "lon": -75.1932,
        "website": "https://www.upenn.edu",
        "department": "Electrical and Systems Engineering",
        "department_abbr": "ESE",
        "degree": "PhD in Electrical and Systems Engineering",
        "deadline_in_days": 15, "tier": "safety", "fee": 90,
        "status": "submitted", "submitted_days_ago": 1,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "professor": "Marcus Whitfield", "title": "Professor",
        "areas": ["Optimal power flow", "Grid resilience"],
        "contact_status": "timed_out",
        "approved_days_ago": 31, "sent_days_ago": 30,
    },
    {
        "school": "Columbia University", "abbr": "Columbia",
        "city": "New York", "state": "NY", "lat": 40.8075, "lon": -73.9626,
        "website": "https://www.columbia.edu",
        "department": "Electrical Engineering",
        "department_abbr": "EE",
        "degree": "PhD in Electrical Engineering",
        "deadline_in_days": -18, "tier": "safety", "fee": 85,
        "status": "rejected", "submitted_days_ago": 35,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "application_notes": "Decision letter received.",
        "professor": "Sofia Lindgren", "title": "Associate Professor",
        "areas": ["Electricity markets", "Energy storage"],
        "contact_status": "replied_no",
        "approved_days_ago": 41, "sent_days_ago": 40, "replied_days_ago": 33,
        "contact_notes": "Suggested that I contact another group.",
    },
    {
        "school": "University of Colorado Boulder", "abbr": "CU Boulder",
        "city": "Boulder", "state": "CO", "lat": 40.0076, "lon": -105.2659,
        "website": "https://www.colorado.edu",
        "department": "Electrical, Computer and Energy Engineering",
        "department_abbr": "ECEE",
        "degree": "PhD in Electrical Engineering",
        "deadline_in_days": -30, "tier": "safety", "fee": 60,
        "status": "admitted", "submitted_days_ago": 45,
        "sop": True, "cv": True, "letters": True, "transcript": True,
        "application_notes": "Offer letter received. Visit day is in March.",
        "professor": "Owen Hartley", "title": "Professor",
        "areas": ["Renewable integration", "Distribution grids"],
        "contact_status": "sent",
        "approved_days_ago": 9, "sent_days_ago": 8,
    },
    {
        "school": "University of Maryland, College Park", "abbr": "Maryland",
        "city": "College Park", "state": "MD", "lat": 38.9869, "lon": -76.9426,
        "website": "https://www.umd.edu",
        "department": "Electrical and Computer Engineering",
        "department_abbr": "ECE",
        "degree": "PhD in Electrical Engineering",
        "deadline_in_days": 36, "tier": "safety", "fee": 75,
        "status": "researching",
        "sop": False, "cv": True, "letters": False, "transcript": False,
        "professor": "Hannah Brandt", "title": "Assistant Professor",
        "areas": ["Grid resilience", "Optimal power flow"],
        "contact_status": "queued",
    },
]

# More professors, so that each program has between one and four people
# to contact. "abbr" says which school's program the professor belongs to.
# They get rank 2, 3 and 4 in the order they are listed here.
# These professors are made up, like the ones above.
MORE_PROFESSORS = [
    {
        "abbr": "MIT", "professor": "Grace Liang", "title": "Assistant Professor",
        "areas": ["Energy storage", "Electricity markets"],
        "contact_status": "timed_out",
        "approved_days_ago": 25, "sent_days_ago": 24,
    },
    {
        "abbr": "MIT", "professor": "Victor Almeida", "title": "Professor",
        "areas": ["Grid resilience"],
        "contact_status": "queued",
    },
    {
        "abbr": "Stanford", "professor": "Miriam Oduya", "title": "Assistant Professor",
        "areas": ["Renewable integration", "Energy storage"],
        "contact_status": "drafted",
        "approved_days_ago": 1,
    },
    {
        "abbr": "UC Berkeley", "professor": "Lucas Brennan", "title": "Associate Professor",
        "areas": ["Grid resilience", "Distribution grids"],
        "contact_status": "sent",
        "approved_days_ago": 11, "sent_days_ago": 10,
    },
    {
        "abbr": "UC Berkeley", "professor": "Yuki Tanabe", "title": "Professor",
        "areas": ["Unit commitment"],
        "contact_status": "queued",
    },
    {
        "abbr": "Georgia Tech", "professor": "Farah Siddiqui", "title": "Associate Professor",
        "areas": ["Electricity markets", "Demand response"],
        "contact_status": "replied_no",
        "approved_days_ago": 21, "sent_days_ago": 20, "replied_days_ago": 15,
        "contact_notes": "The group is full for Fall 2027.",
    },
    {
        "abbr": "Georgia Tech", "professor": "Diego Ramirez-Soto", "title": "Assistant Professor",
        "areas": ["Renewable integration", "Optimal power flow"],
        "contact_status": "sent",
        "approved_days_ago": 7, "sent_days_ago": 6,
    },
    {
        "abbr": "Georgia Tech", "professor": "Paul Eckhardt", "title": "Professor",
        "areas": ["Grid resilience"],
        "contact_status": "queued",
    },
    {
        "abbr": "Purdue", "professor": "Ahmed Saleh", "title": "Assistant Professor",
        "areas": ["Optimal power flow", "Grid resilience"],
        "contact_status": "queued",
    },
    {
        "abbr": "UIUC", "professor": "Brian Kowalski", "title": "Professor",
        "areas": ["Optimal power flow", "Grid resilience"],
        "contact_status": "replied_yes",
        "approved_days_ago": 18, "sent_days_ago": 17, "replied_days_ago": 12,
        "contact_notes": "Invited me to a group meeting on Zoom.",
    },
    {
        "abbr": "UIUC", "professor": "Mei-Ling Zhou", "title": "Assistant Professor",
        "areas": ["Energy storage"],
        "contact_status": "timed_out",
        "approved_days_ago": 24, "sent_days_ago": 23,
    },
    {
        "abbr": "UT Austin", "professor": "Rosa Delgado", "title": "Associate Professor",
        "areas": ["Demand response", "Distribution grids"],
        "contact_status": "drafted",
        "approved_days_ago": 1,
    },
    {
        "abbr": "UC San Diego", "professor": "Nikolai Petrov", "title": "Professor",
        "areas": ["Optimal power flow", "Electricity markets"],
        "contact_status": "queued",
    },
    {
        "abbr": "CMU", "professor": "Chloe Fairbanks", "title": "Assistant Professor",
        "areas": ["Electricity markets", "Renewable integration"],
        "contact_status": "replied_yes",
        "approved_days_ago": 13, "sent_days_ago": 12, "replied_days_ago": 8,
        "contact_notes": "Asked me to name the group in my statement.",
    },
    {
        "abbr": "CMU", "professor": "Vikram Nair", "title": "Professor",
        "areas": ["Unit commitment", "Optimal power flow"],
        "contact_status": "sent",
        "approved_days_ago": 5, "sent_days_ago": 4,
    },
    {
        "abbr": "CMU", "professor": "Elise Moreau", "title": "Associate Professor",
        "areas": ["Demand response"],
        "contact_status": "queued",
    },
    {
        "abbr": "Cornell", "professor": "Gabriel Okafor", "title": "Assistant Professor",
        "areas": ["Energy storage", "Grid resilience"],
        "contact_status": "queued",
    },
    {
        "abbr": "Michigan", "professor": "Daniel Hoffmann", "title": "Professor",
        "areas": ["Distribution grids", "Renewable integration"],
        "contact_status": "drafted",
        "approved_days_ago": 2,
    },
    {
        "abbr": "Michigan", "professor": "Leah Whitmore", "title": "Assistant Professor",
        "areas": ["Electricity markets"],
        "contact_status": "queued",
    },
    {
        "abbr": "Texas A&M", "professor": "Mateo Villanueva", "title": "Associate Professor",
        "areas": ["Unit commitment", "Electricity markets"],
        "contact_status": "replied_yes",
        "approved_days_ago": 44, "sent_days_ago": 43, "replied_days_ago": 38,
        "contact_notes": "Offered a research assistant position.",
    },
    {
        "abbr": "UCLA", "professor": "Hye-jin Park", "title": "Associate Professor",
        "areas": ["Energy storage", "Grid resilience"],
        "contact_status": "queued",
    },
    {
        "abbr": "Northwestern", "professor": "Aaron Feldman", "title": "Professor",
        "areas": ["Electricity markets", "Optimal power flow"],
        "contact_status": "drafted",
        "approved_days_ago": 3,
    },
    {
        "abbr": "Northwestern", "professor": "Zara Haddad", "title": "Assistant Professor",
        "areas": ["Demand response", "Unit commitment"],
        "contact_status": "queued",
    },
    {
        "abbr": "Penn", "professor": "Clara Jensen", "title": "Assistant Professor",
        "areas": ["Distribution grids", "Energy storage"],
        "contact_status": "sent",
        "approved_days_ago": 14, "sent_days_ago": 13,
    },
    {
        "abbr": "Columbia", "professor": "Ethan Caldwell", "title": "Professor",
        "areas": ["Renewable integration", "Demand response"],
        "contact_status": "timed_out",
        "approved_days_ago": 39, "sent_days_ago": 38,
    },
    {
        "abbr": "Maryland", "professor": "Kwame Asante", "title": "Associate Professor",
        "areas": ["Electricity markets", "Distribution grids"],
        "contact_status": "queued",
    },
]


def days_ago(number):
    """Turn "5 days ago" into a date. None stays None."""
    if number is None:
        return None
    return date.today() - timedelta(days=number)


def add_professor(program, person, rank, areas):
    """Create one Contact from a dictionary in SAMPLE_ROWS or MORE_PROFESSORS."""
    # The reply window starts on the day the email was sent.
    sent_on = days_ago(person.get("sent_days_ago"))
    if sent_on is None:
        reply_due = None
    else:
        reply_due = sent_on + timedelta(days=Contact.REPLY_WINDOW_DAYS)

    contact = Contact.objects.create(
        program=program, professor=person["professor"], title=person["title"],
        rank=rank, status=person["contact_status"],
        approved_on=days_ago(person.get("approved_days_ago")),
        sent_on=sent_on, reply_due=reply_due,
        replied_on=days_ago(person.get("replied_days_ago")),
        notes=person.get("contact_notes", ""),
    )
    for area_name in person["areas"]:
        contact.research_areas.add(areas[area_name])


class Command(BaseCommand):
    help = "Fill the database with sample data and a demo admin account."

    def handle(self, *args, **options):
        if School.objects.exists():
            self.stdout.write("Sample data is already loaded. Nothing was changed.")
            return

        # The demo admin account for the /admin/ pages.
        if not User.objects.filter(username=DEMO_USERNAME).exists():
            User.objects.create_superuser(DEMO_USERNAME, "demo@example.com", DEMO_PASSWORD)

        # Research areas. Keep them in a dictionary so that a professor
        # can be tagged by the name of the area.
        areas = {}
        for name in AREA_NAMES:
            areas[name] = ResearchArea.objects.create(name=name)

        # Keep the programs in a dictionary too, so that MORE_PROFESSORS
        # can find a program by the short name of its school.
        programs = {}

        for row in SAMPLE_ROWS:
            school = School.objects.create(
                name=row["school"], abbr=row["abbr"],
                city=row["city"], state=row["state"],
                lat=row["lat"], lon=row["lon"], website=row["website"],
            )

            program = Program.objects.create(
                school=school, department=row["department"],
                department_abbr=row["department_abbr"], degree=row["degree"],
                deadline=date.today() + timedelta(days=row["deadline_in_days"]),
                tier=row["tier"], fee=row["fee"],
            )
            programs[row["abbr"]] = program

            Application.objects.create(
                program=program, status=row["status"],
                submitted_on=days_ago(row.get("submitted_days_ago")),
                sop_done=row["sop"], cv_done=row["cv"],
                letters_done=row["letters"], transcript_done=row["transcript"],
                notes=row.get("application_notes", ""),
            )

            # The professor in the row is the first one to contact.
            add_professor(program, row, 1, areas)

        for person in MORE_PROFESSORS:
            program = programs[person["abbr"]]
            # The next rank is one more than the number of professors
            # that this program already has.
            rank = program.contact_set.count() + 1
            add_professor(program, person, rank, areas)

        self.stdout.write("Sample data loaded.")
        self.stdout.write("Demo admin login: " + DEMO_USERNAME + " / " + DEMO_PASSWORD)
