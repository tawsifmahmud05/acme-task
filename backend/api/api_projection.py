from flask_restx import Resource, Namespace, fields
from http import HTTPStatus
from database.session import start_session
from data_classes import Camera, Projection, Undistortion, SourcePoints, DestinationPoints
from flask import request
from sqlalchemy.orm import joinedload

projection_ns = Namespace("projection", description="Operations related to projections per camera")

projection_model = projection_ns.model(
    "Projection",
    {
        "projection_id": fields.String(description="Projection ID"),
        "name": fields.String(description="Projection name"),
        "order_index": fields.Integer(description="Ordering index")
    }
)


@projection_ns.route('/camera/<uuid:camera_id>/projections')
class ProjectionList(Resource):
    @projection_ns.response(HTTPStatus.OK, "List projections", [projection_model])
    def get(self, camera_id):
        session_db = start_session()
        camera: Camera = session_db.query(Camera).options(joinedload(Camera.projections)).filter_by(camera_id=camera_id).first()
        if camera is None:
            session_db.close()
            return {"message": "Camera not found"}, HTTPStatus.NOT_FOUND
        projections = [
            {"projection_id": str(p.projection_id), "name": p.name, "order_index": p.order_index}
            for p in sorted(camera.projections, key=lambda p: p.order_index)
        ]
        session_db.close()
        return projections, HTTPStatus.OK

    @projection_ns.response(HTTPStatus.CREATED, "Projection created", projection_model)
    def post(self, camera_id):
        """Create a new projection. If payload has source_projection_id, duplicate from it."""
        session_db = start_session()
        camera: Camera = session_db.query(Camera).options(joinedload(Camera.projections)).filter_by(camera_id=camera_id).first()
        if camera is None:
            session_db.close()
            return {"message": "Camera not found"}, HTTPStatus.NOT_FOUND

        payload = request.get_json(silent=True) or {}
        src_id = payload.get("source_projection_id")
        name = payload.get("name")

        next_index = (max([p.order_index for p in camera.projections]) + 1) if len(camera.projections) > 0 else 1
        new_proj = Projection(camera_id=camera_id, name=name or f"Projection {next_index}", order_index=next_index)
        session_db.add(new_proj)
        session_db.flush()

        if src_id:
            # Duplicate undistortion and points
            src_proj: Projection = session_db.query(Projection).options(
                joinedload(Projection.undistortion),
                joinedload(Projection.source_points),
                joinedload(Projection.destination_points)
            ).filter_by(projection_id=src_id).first()
            if src_proj and src_proj.undistortion:
                u = src_proj.undistortion
                session_db.add(Undistortion(camera_id=camera_id, projection_id=new_proj.projection_id,
                                            x=u.x, y=u.y, w=u.w, h=u.h, k1=u.k1, k2=u.k2, p1=u.p1, p2=u.p2, k3=u.k3, zoom=u.zoom))
            else:
                session_db.add(Undistortion(camera_id=camera_id, projection_id=new_proj.projection_id))

            if src_proj and len(src_proj.source_points) == 4 and len(src_proj.destination_points) == 4:
                for spt in src_proj.source_points:
                    session_db.add(SourcePoints(camera_id=camera_id, projection_id=new_proj.projection_id, index=spt.index, x=spt.x, y=spt.y))
                for dpt in src_proj.destination_points:
                    session_db.add(DestinationPoints(camera_id=camera_id, projection_id=new_proj.projection_id, index=dpt.index, x=dpt.x, y=dpt.y))
            else:
                for i in range(4):
                    session_db.add(SourcePoints(camera_id=camera_id, projection_id=new_proj.projection_id, index=i+1))
                    session_db.add(DestinationPoints(camera_id=camera_id, projection_id=new_proj.projection_id, index=i+1))
        else:
            # Initialize empty undistortion and 4 points
            session_db.add(Undistortion(camera_id=camera_id, projection_id=new_proj.projection_id))
            for i in range(4):
                session_db.add(SourcePoints(camera_id=camera_id, projection_id=new_proj.projection_id, index=i+1))
                session_db.add(DestinationPoints(camera_id=camera_id, projection_id=new_proj.projection_id, index=i+1))

        session_db.commit()
        result = {"projection_id": str(new_proj.projection_id), "name": new_proj.name, "order_index": new_proj.order_index}
        session_db.close()
        return result, HTTPStatus.CREATED


@projection_ns.route('/camera/<uuid:camera_id>/projections/<uuid:projection_id>')
class ProjectionItem(Resource):
    @projection_ns.response(HTTPStatus.OK, "Projection updated")
    def patch(self, camera_id, projection_id):
        session_db = start_session()
        payload = request.get_json() or {}
        proj: Projection = session_db.query(Projection).filter_by(camera_id=camera_id, projection_id=projection_id).first()
        if proj is None:
            session_db.close()
            return {"message": "Projection not found"}, HTTPStatus.NOT_FOUND
        if "name" in payload and payload["name"]:
            proj.name = payload["name"]
        if "order_index" in payload and isinstance(payload["order_index"], int):
            proj.order_index = payload["order_index"]
        session_db.commit()
        session_db.close()
        return {"message": "Projection updated"}, HTTPStatus.OK

    @projection_ns.response(HTTPStatus.NO_CONTENT, "Projection deleted")
    def delete(self, camera_id, projection_id):
        session_db = start_session()
        proj: Projection = session_db.query(Projection).filter_by(camera_id=camera_id, projection_id=projection_id).first()
        if proj is None:
            session_db.close()
            return {"message": "Projection not found"}, HTTPStatus.NOT_FOUND
        session_db.delete(proj)
        session_db.commit()
        session_db.close()
        return "", HTTPStatus.NO_CONTENT





