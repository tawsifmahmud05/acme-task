from flask_restx import Resource
from http import HTTPStatus
from data_classes.undistortion import undistortion_model, undistortion_ns
from database.session import start_session
from data_classes import Camera
from flask import request
from sqlalchemy.orm import joinedload


# Handles PUT for undistortion parameters of a specific camera
@undistortion_ns.route('/camera/<uuid:camera_id>/undistortion')
class UndistortionRes(Resource):
    @undistortion_ns.response(HTTPStatus.OK, "Undistortion parameters correctly put", undistortion_model)
    @undistortion_ns.response(HTTPStatus.UNAUTHORIZED, "Token is invalid")
    @undistortion_ns.response(HTTPStatus.BAD_REQUEST, "Missing required fields or fields have incorrect types")
    @undistortion_ns.response(HTTPStatus.UNPROCESSABLE_ENTITY, "Provided data is invalid")
    @undistortion_ns.response(HTTPStatus.LOCKED, "Undistortion parameters don't exist")
    # Updates the undistortion values of the currently selected camera in de database
    def put(self, camera_id):
        session_db = start_session()
        data = request.get_json()
        # Backward-compatible: update first projection's undistortion
        camera: Camera = session_db.query(Camera).filter_by(camera_id=camera_id).first()

        # If projections exist, update first one; else fallback to camera.undistortion
        if hasattr(camera, "projections") and len(camera.projections) > 0:
            projection = sorted(camera.projections, key=lambda p: p.order_index)[0]
            if projection.undistortion is None:
                from data_classes import Undistortion
                projection.undistortion = Undistortion(camera_id=camera_id, projection_id=projection.projection_id)
            projection.undistortion.update_undistortion_parameters(data)
        else:
            camera.undistortion.update_undistortion_parameters(data)

        session_db.commit()
        session_db.close()
        return "Undistortion params updated", HTTPStatus.OK


@undistortion_ns.route('/camera/<uuid:camera_id>/projections/<uuid:projection_id>/undistortion')
class ProjectionUndistortionRes(Resource):
    @undistortion_ns.response(HTTPStatus.OK, "Projection undistortion updated", undistortion_model)
    def put(self, camera_id, projection_id):
        session_db = start_session()
        data = request.get_json()
        from data_classes import Projection as ProjectionModel, Undistortion as UndModel
        proj = session_db.query(ProjectionModel).filter_by(camera_id=camera_id, projection_id=projection_id).first()
        if proj is None:
            session_db.close()
            return {"message": "Projection not found"}, HTTPStatus.NOT_FOUND
        if proj.undistortion is None:
            proj.undistortion = UndModel(camera_id=camera_id, projection_id=projection_id)
        proj.undistortion.update_undistortion_parameters(data)
        session_db.commit()
        session_db.close()
        return "Undistortion params updated", HTTPStatus.OK
