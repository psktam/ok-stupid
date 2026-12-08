import os
from datetime import datetime
from flask import Flask, redirect, render_template, request
import json
import random

import flask
import flask_login
import markdown
import plotly.graph_objects as go
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.utils import secure_filename
import yaml

from . import blog
from . import login as app_login
from .dank_memes import MEMES
from . import resources
# from .isd_apps import isds_to_districts, districts_to_isds


flask_app = Flask(__name__)
flask_app.wsgi_app = ProxyFix(
    flask_app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1
)
flask_app.register_blueprint(MEMES, url_prefix="/memes")
flask_app.secret_key = "super secret string"
login_manager = app_login.get_login_manager()
login_manager.init_app(flask_app)

# app = DispatcherMiddleware(
#     flask_app,
#     {
#         "/isds-to-districts": isds_to_districts.app.server,
#         "/districts-to-isds": districts_to_isds.app.server,
#     },
# )
# isds_to_districts.initialize()
# districts_to_isds.initialize()


@flask_app.route("/")
def main():
    with open("okstupid/static/markdowns/main_splash.md", "r") as fh:
        html = markdown.markdown(fh.read())
    return render_template(
        "main.html",
        title="welcome to a life",
        mkd_text=html,
        music_id=resources.TRACKS["welcome to my life"],
    )


@flask_app.get("/login")
def login_get():
    return """
    <form method=post>
    Username: <input name="username"><br>
    Password: <input name="password" type=password><br>
    <button>Log In</button>
    </form>
    """


@flask_app.post("/login")
def login_post():
    user = app_login.users.get(request.form["username"])
    if user is None or user.password != request.form["password"]:
        return redirect(flask.url_for("login"))

    flask_login.login_user(user)
    return flask.redirect(flask.url_for("protected"))


@flask_app.post("/fileUpload")
@flask_login.login_required
def file_upload():
    """
    Upload a file to the server
    """

    image_file = request.files["image_file"]
    fname = f"/static/images/{secure_filename(image_file.filename)}"
    image_file.save(f"okstupid{fname}")

    return json.dumps({"success": True, "image_path": fname})


@flask_app.route("/protected")
@flask_login.login_required
def protected():
    return f"""YOU ARE IN SECRET LAND! Logged in as {flask_login.current_user.id}"""


@flask_app.route("/cat")
def cat():
    with open("okstupid/static/markdowns/cat.md", "r") as fh:
        html = markdown.markdown(fh.read())

    return render_template(
        "main.html",
        title="mah boi",
        mkd_text=html,
        music_id=resources.TRACKS["space lion"],
    )


@flask_app.route("/tom")
def tom():
    with open("okstupid/static/markdowns/tom.md", "r") as fh:
        html = markdown.markdown(fh.read())

    return render_template(
        "main.html",
        title="EVIL TOM",
        mkd_text=html,
        music_id=resources.TRACKS["DOOM"],
    )


@flask_app.route("/cat/freddi")
def freddi():
    """
    Serve random images of Freddi
    """
    return render_template(
        "cat.html", catName="freddi", music_id=resources.TRACKS["mr rogers theme"]
    )


@flask_app.route("/cat/tommi")
def tommi():
    """
    Serve random images of EVIL
    """
    return render_template(
        "cat.html", catName="tommi", music_id=resources.TRACKS["DOOM"]
    )


@flask_app.route("/blog/admin")
@flask_login.login_required
def blog_admin():
    con = blog.get_sql_connection()
    blog_entries = blog.load_blog_entries(con)

    return render_template(
        "blog_admin.html", title="blog admin page", blog_entries=blog_entries
    )


@flask_app.route("/cat/freddi/new_image")
def get_new_freddi_image():
    """
    API endpoint to just get a filename of freddi
    """
    filepath_base = "okstupid/static/freddi-images/"
    all_images = [
        fname for fname in os.listdir(filepath_base) if not fname.endswith(".yml")
    ]

    with open("okstupid/static/freddi-images/captions.yml", "r") as fh:
        captions = yaml.load(fh, yaml.SafeLoader)

    img_to_captions = {img_spec["path"]: img_spec for img_spec in captions}
    img_to_return = all_images[random.randint(0, len(all_images) - 1)]
    img_spec = img_to_captions.get(
        img_to_return, {"path": img_to_return, "caption": "Freddi luvs u"}
    )

    return json.dumps(img_spec)


@flask_app.route("/cat/tommi/new_image")
def get_new_tommi_image():
    """
    API endpoint to get random images of EVIL TOM
    """
    filepath_base = "okstupid/static/tommi-images/"
    all_images = [
        fname for fname in os.listdir(filepath_base) if not fname.endswith(".yml")
    ]

    with open("okstupid/static/tommi-images/captions.yml", "r") as fh:
        captions = yaml.load(fh, yaml.SafeLoader)

    img_to_captions = {img_spec["path"]: img_spec for img_spec in captions}
    img_to_return = all_images[random.randint(0, len(all_images) - 1)]
    img_spec = img_to_captions.get(
        img_to_return,
        {"path": img_to_return, "caption": "Tommi HATES U; GIVE ME MONEY"},
    )

    return json.dumps(img_spec)


@flask_app.route("/ev")
def ev():
    with open("okstupid/static/markdowns/ev_conversion.md", "r") as fh:
        html = markdown.markdown(fh.read())

    return render_template(
        "main.html", title="EV", mkd_text=html, music_id=resources.TRACKS["space lion"]
    )


@flask_app.route("/blog")
def blog_():
    # Generate a markdown string of a list of links of blog entries
    link_list = blog.generate_blog_nav_md()

    return render_template(
        "main.html",
        title="my blog",
        mkd_text=markdown.markdown(link_list),
        music_id=resources.TRACKS["space lion"],
    )


@flask_app.route("/blog/<blog_id_slug>")
def get_blog_page(blog_id_slug: str):
    blog_id = int(blog_id_slug[6:])
    con = blog.get_sql_connection()
    blog_entry, raw_text = blog.BlogEntry.load(con, blog_id)

    html = markdown.markdown(raw_text)
    blog_nav_txt = markdown.markdown(blog.generate_blog_nav_md())
    blog_nav_buttons = blog.generate_nav_buttons(blog_entry)

    if blog_entry.track_tag is None or blog_entry.track_tag == "None":
        song = random.choice(list(resources.TRACKS.keys()))
    else:
        song = blog_entry.track_tag

    return render_template(
        "blog.html",
        title=blog_entry.title,
        nav_text=blog_nav_txt,
        mkd_text=html,
        nav_buttons=blog_nav_buttons,
        music_id=resources.TRACKS[song],
    )


@flask_app.route("/blog/<blog_id_slug>/edit")
@flask_login.login_required
def edit_blog_page(blog_id_slug: str):
    blog_id = int(blog_id_slug[6:])
    con = blog.get_sql_connection()
    blog_entry, raw_text = blog.BlogEntry.load(con, blog_id)
    return render_template(
        "blog_edit_page.html",
        title=blog_entry.title,
        track_tag=blog_entry.track_tag,
        create_date=blog_entry.create_date.strftime("%Y-%m-%d"),
        available_tracks=sorted(resources.TRACKS.keys()),
        blog_id=blog_id_slug,
        initial_text=raw_text,
    )


@flask_app.route("/blog/<blog_id_slug>/save", methods=["POST"])
@flask_login.login_required
def save_blog_page(blog_id_slug: str):
    blog_id = int(blog_id_slug[6:])
    con = blog.get_sql_connection()
    blog_entry = blog.BlogEntry.load_only_blog_entry(con, blog_id)
    blog_entry.title = request.form["title"]
    blog_entry.create_date = datetime.strptime(request.form["create_date"], "%Y-%m-%d")
    if request.form["track"] not in resources.TRACKS:
        track_tag = None
    else:
        track_tag = request.form["track"]
    blog_entry.track_tag = track_tag

    blog_entry.update_blog_entry(con, request.form["content"])

    return redirect(
        flask.url_for("edit_blog_page", blog_id_slug=blog_id_slug), code=302
    )


@flask_app.route("/blog/add")
def add_blog_page():
    return render_template(
        "blog_edit_page.html",
        title="Title",
        track_tag=None,
        create_date=datetime.now().strftime("%Y-%m-%d"),
        available_tracks=sorted(resources.TRACKS.keys()),
        blog_id="",
        initial_text="",
    )


@flask_app.route("/blog/create_new", methods=["POST"])
@flask_login.login_required
def create_blog_post():
    con = blog.get_sql_connection()
    if request.form["track"] not in resources.TRACKS:
        track_tag = None
    else:
        track_tag = request.form["track"]
    entry = blog.BlogEntry(
        create_date=datetime.strptime(request.form["create_date"], "%Y-%m-%d"),
        title=request.form["title"],
        track_tag=track_tag,
    )
    entry.insert_new_blog_entry(con, request.form["content"])
    return redirect(
        flask.url_for("edit_blog_page", blog_id_slug=f"entry-{entry.id}"), code=302
    )


@flask_app.route("/blog/<blog_id_slug>/delete")
@flask_login.login_required
def delete_blog_entry(blog_id_slug: str):
    blog_id = int(blog_id_slug[6:])
    con = blog.get_sql_connection()
    blog.delete_blog_entry(con, blog_id)
    return redirect("/blog/admin")


@flask_app.route("/karaoke-list")
def karaoke_list():
    return redirect(
        "https://music.youtube.com/playlist?list=PLowuBbuIg1YINrsTBchxyk0eB-0pT3OYp&si=x-teddp5rRcUjyVg",
        code=307,
    )


@flask_app.route("/more-about-me")
def more_about_me():
    with open("okstupid/static/markdowns/more_about_me.md", "r") as fh:
        html = markdown.markdown(fh.read())

    return render_template(
        "main.html",
        title="more sincere",
        mkd_text=html,
        music_id=resources.TRACKS["space lion"],
    )


@flask_app.route("/plotly-demo")
def plotly_demo():
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, 1, 2], y=[2, 1, 1]))

    figjson = fig.to_json()

    return render_template(
        "plotly_page.html",
        title="plotly demo",
        graph_json=figjson,
        music_id=resources.TRACKS["space lion"],
    )
