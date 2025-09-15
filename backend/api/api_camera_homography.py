from flask_restx import Resource
from http import HTTPStatus
from data_classes.point import point_model, point_ns
from database.session import start_session
from data_classes import Camera, SourcePoints, DestinationPoints
from flask import request
from sqlalchemy.orm import joinedload


# Handles PUT for homography source- and destination points of a specific camera
@point_ns.route('/camera/<uuid:camera_id>/homography')
class HomographyRes(Resource):
    @point_ns.response(HTTPStatus.OK, "Homography points correctly put", point_model)
    @point_ns.response(HTTPStatus.UNAUTHORIZED, "Token is invalid")
    @point_ns.response(HTTPStatus.BAD_REQUEST, "Missing required fields or fields have incorrect types")
    @point_ns.response(HTTPStatus.UNPROCESSABLE_ENTITY, "Provided data is invalid")
    @point_ns.response(HTTPStatus.LOCKED, "Homography points don't exist")
    # Updates the homography point values of the currently selected camera in the database
    def put(self, camera_id):
        session_db = start_session()
        camera: Camera = session_db.query(Camera).filter_by(camera_id=camera_id).first()
        data = request.get_json()
        # Backward-compatible: write to first projection if available
        if hasattr(camera, "projections") and len(camera.projections) > 0:
            projection = sorted(camera.projections, key=lambda p: p.order_index)[0]
            # Ensure 4 points exist
            if len(projection.source_points) == 0:
                for i in range(4):
                    session_db.add(SourcePoints(camera_id=camera.camera_id, projection_id=projection.projection_id, index=i+1))
                session_db.flush()
            if len(projection.destination_points) == 0:
                for i in range(4):
                    session_db.add(DestinationPoints(camera_id=camera.camera_id, projection_id=projection.projection_id, index=i+1))
                session_db.flush()

            for src_pt in projection.source_points:
                src_pt.update_point(data[0][str(src_pt.index)])

            for dst_pt in projection.destination_points:
                dst_pt.update_point(data[1][str(dst_pt.index)])
        else:
            for src_pt in camera.source_points:
                src_pt.update_point(data[0][str(src_pt.index)])

            for dst_pt in camera.destination_points:
                dst_pt.update_point(data[1][str(dst_pt.index)])


@point_ns.route('/camera/<uuid:camera_id>/projections/<uuid:projection_id>/homography')
class ProjectionHomographyRes(Resource):
    @point_ns.response(HTTPStatus.OK, "Projection homography updated", point_model)
    def put(self, camera_id, projection_id):
        session_db = start_session()
        from data_classes import Projection as ProjectionModel, SourcePoints as SrcModel, DestinationPoints as DstModel
        proj = (
            session_db.query(ProjectionModel)
            .options(joinedload(ProjectionModel.source_points), joinedload(ProjectionModel.destination_points))
            .filter_by(camera_id=camera_id, projection_id=projection_id)
            .first()
        )
        if proj is None:
            session_db.close()
            return {"message": "Projection not found"}, HTTPStatus.NOT_FOUND
        data = request.get_json()
        if len(proj.source_points) == 0:
            for i in range(4):
                session_db.add(SrcModel(camera_id=camera_id, projection_id=projection_id, index=i+1))
            session_db.flush()
        if len(proj.destination_points) == 0:
            for i in range(4):
                session_db.add(DstModel(camera_id=camera_id, projection_id=projection_id, index=i+1))
            session_db.flush()
        for src_pt in proj.source_points:
            src_pt.update_point(data[0][str(src_pt.index)])
        for dst_pt in proj.destination_points:
            dst_pt.update_point(data[1][str(dst_pt.index)])
        session_db.commit()
        session_db.close()
        return "Homography points updated", HTTPStatus.OK

        session_db.commit()
        session_db.close()
        return "Homography points updated", HTTPStatus.OK
