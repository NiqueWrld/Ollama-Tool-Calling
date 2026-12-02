import unittest
import json

from app.modules.Module Name.controller import Module NameController


def test_index():
    Module Name_controller = Module NameController()
    result = Module Name_controller.index()
    assert result == {'message': 'Hello, World!'}
