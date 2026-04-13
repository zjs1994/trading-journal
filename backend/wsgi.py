from app import create_app
from config import Config

application = create_app()

if __name__ == "__main__":
    application.run(
        host=Config.APP_HOST,
        port=Config.APP_PORT,
        debug=Config.APP_DEBUG,
    )
