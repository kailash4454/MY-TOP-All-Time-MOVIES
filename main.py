from flask import Flask, render_template, redirect, url_for, request
from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Float
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired
import requests

themoviedb_api_key = "88cafe95634ae9c6c2232cd7a5c5fb41"
themoviedb_url = "https://api.themoviedb.org/3/search/movie"

app = Flask(__name__)
app.config['SECRET_KEY'] = '8BYkEfBA6O6donzWlSihBXox7C0sKR6b'
Bootstrap5(app)

# CREATE DB
class Base(DeclarativeBase):
    pass

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///movies.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)


# CREATE TABLE
class Movies(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    year: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[str] = mapped_column(String, nullable=False)
    rating: Mapped[float] = mapped_column(Float)
    ranking: Mapped[int] = mapped_column(Integer)
    review: Mapped[str] = mapped_column(String)
    img_url: Mapped[str] = mapped_column(String, nullable=False)


with app.app_context():
    db.create_all()


# second_movie = Movies(
#     title="Avatar The Way of Water",
#     year=2022,
#     description="Set more than a decade after the events of the first film, learn the story of the Sully family (Jake, Neytiri, and their kids), the trouble that follows them, the lengths they go to keep each other safe, the battles they fight to stay alive, and the tragedies they endure.",
#     rating=7.3,
#     ranking=9,
#     review="I liked the water.",
#     img_url="https://image.tmdb.org/t/p/w500/t6HIqrRAclMCA60NsSmeqe9RmNV.jpg"
# )
#
# with app.app_context():
#     db.session.add(second_movie)
#     db.session.commit()

class RateMovieForm(FlaskForm):
    update_rating = StringField("Your Rating Out of 10 e.g. 7.5", validators=[DataRequired()])
    update_review = StringField("Your Review", validators=[DataRequired()])
    submit = SubmitField("Done")

class AddMovie(FlaskForm):
    title = StringField("Movie Title", validators=[DataRequired()])
    submit = SubmitField("Add Movie")

headers = {
            'Authorization': 'Bearer eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiI4OGNhZmU5NTYzNGFlOWM2YzIyMzJjZDdhNWM1ZmI0MSIsIm5iZiI6MTc2Mzg4ODUyOC44NjYsInN1YiI6IjY5MjJjZDkwZTNhOGJlZTMwNzMyYTY4NCIsInNjb3BlcyI6WyJhcGlfcmVhZCJdLCJ2ZXJzaW9uIjoxfQ.0Uc7OSOjThq89AQ5Yad6y7jW4jxORmMQo07B3jlDN3s',
            'accept': 'application/json',
        }

@app.route("/")
def home():
    result = db.session.execute(db.select(Movies).order_by(Movies.rating))
    all_movies = result.scalars().all()
    i = len(all_movies)
    for movie in all_movies:
        movie.ranking = i
        db.session.commit()
        i -= 1
    return render_template("index.html", movies=all_movies)

@app.route("/edit", methods=["GET", "POST"])
def edit_rating_review():
    form = RateMovieForm()
    movie_id = request.args.get('id')
    selected_movie = db.get_or_404(Movies, movie_id)
    print(request.method)
    if request.method == "POST":
        selected_movie.rating = float(form.update_rating.data)
        selected_movie.review = form.update_review.data
        db.session.commit()
        return redirect(url_for('home'))
    return render_template("edit.html", movie=selected_movie, form=form)

@app.route("/delete")
def delete_movie():
    movie_id = request.args.get('id')
    movie_to_delete = db.get_or_404(Movies, movie_id)
    db.session.delete(movie_to_delete)
    db.session.commit()
    return redirect(url_for('home'))


@app.route("/add", methods=["GET", "POST"])
def add_movie():
    form = AddMovie()
    if form.validate_on_submit():
        movie_title = form.title.data
        params = {
            "query": movie_title,
            "appid": themoviedb_api_key
        }


        response = requests.get(themoviedb_url, params=params, headers=headers)
        all_movies = response.json()['results']
        return render_template("select.html", movies=all_movies)
    return render_template("add.html", form=form)

@app.route("/selected/movie")
def selected_movie_to_add():
    form = RateMovieForm()
    movie_id = request.args.get('id')
    if movie_id:
        response = requests.get(f"https://api.themoviedb.org/3/movie/{movie_id}", headers=headers)
        data = response.json()
        # print(response.json())
        # print(data["release_date"].split('-')[0])
        new_movie = Movies(
            title = data["original_title"],
            year = data["release_date"].split('-')[0],
            description = data["overview"],
            rating=0,
            ranking=0,
            review="",
            img_url = f"https://image.tmdb.org/t/p/w500{data['poster_path']}"
        )
        db.session.add(new_movie)
        db.session.commit()
        return redirect(url_for('edit_rating_review', id=new_movie.id))
    return None


if __name__ == '__main__':
    app.run(debug=True)
