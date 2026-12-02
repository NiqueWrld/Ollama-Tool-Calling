from flask import Blueprint, make_response, jsonify
from .controller import Module NameController


Module Name_bp = Blueprint('Module Name', __name__)
Module Name_controller = Module NameController()
@Module Name_bp.route('/', methods=['GET'])
def index():
    """ Example endpoint with simple greeting.
    ---
    tags:
      - Example API
    responses:
      200:
        description: A simple greeting
        schema:
          type: object
          properties:
            data:
              type: object
              properties:
                message:
                  type: string
                  example: "Hello World!"
    """
    result=Module Name_controller.index()
    return make_response(jsonify(data=result))
      