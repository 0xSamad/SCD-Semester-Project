"""Development entry point for NewsHub."""

from newshub import create_app

app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
