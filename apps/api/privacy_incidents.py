"""Incident preparation and delivery evidence. No messages are sent by this module."""
import time
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from privacy_lifecycle import audit, rows


def init_incident_schema(cur):
    cur.execute("""CREATE TABLE IF NOT EXISTS privacy_incidents (
        id SERIAL PRIMARY KEY, discovered_at BIGINT NOT NULL,
        summary TEXT NOT NULL, consequences TEXT NOT NULL, mitigation TEXT NOT NULL,
        user_actions TEXT NOT NULL, contact TEXT NOT NULL,
        board_initial_evidence TEXT NOT NULL DEFAULT '',
        board_detailed_evidence TEXT NOT NULL DEFAULT '',
        user_notification_evidence TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'open', updated_at BIGINT NOT NULL
    )""")


class IncidentDraft(BaseModel):
    discovered_at: int = Field(gt=0)
    summary: str = Field(min_length=10,max_length=4000)
    consequences: str = Field(min_length=5,max_length=4000)
    mitigation: str = Field(min_length=5,max_length=4000)
    user_actions: str = Field(min_length=5,max_length=2000)
    contact: str = Field(min_length=5,max_length=200)


class IncidentEvidence(BaseModel):
    board_initial_evidence: str = Field(max_length=2000)
    board_detailed_evidence: str = Field(max_length=2000)
    user_notification_evidence: str = Field(max_length=2000)
    status: Literal['open','contained','closed']


def incident_router(connect,current_admin):
    router=APIRouter(prefix='/v1/admin/privacy/incidents')
    @router.post('',status_code=201)
    def create(req:IncidentDraft,admin=Depends(current_admin)):
        if req.discovered_at>int(time.time()):raise HTTPException(422,'Discovery time cannot be in the future')
        conn=connect()
        try:
            cur=conn.cursor()
            cur.execute('''INSERT INTO privacy_incidents
                (discovered_at,summary,consequences,mitigation,user_actions,contact,updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id''',
                (req.discovered_at,req.summary,req.consequences,req.mitigation,req.user_actions,req.contact,int(time.time())))
            ident=cur.fetchone()[0];audit(cur,int(admin['sub']),'incident_draft_created',ident);conn.commit()
            return {'id':ident,'detailed_report_due_at':req.discovered_at+72*3600,'delivery':'not_sent'}
        except Exception:conn.rollback();raise
        finally:conn.close()
    @router.get('')
    def listing(admin=Depends(current_admin)):
        conn=connect()
        try:
            cur=conn.cursor();cur.execute('SELECT *,discovered_at+259200 AS detailed_report_due_at FROM privacy_incidents ORDER BY discovered_at DESC LIMIT 100')
            result=rows(cur);audit(cur,int(admin['sub']),'incident_queue_access');conn.commit();return {'items':result}
        finally:conn.close()
    @router.patch('/{incident_id}')
    def evidence(incident_id:int,req:IncidentEvidence,admin=Depends(current_admin)):
        if req.status=='closed' and not all([req.board_initial_evidence.strip(),req.board_detailed_evidence.strip(),req.user_notification_evidence.strip()]):
            raise HTTPException(422,'Record Board and affected-user notification evidence before closing')
        conn=connect()
        try:
            cur=conn.cursor();cur.execute('''UPDATE privacy_incidents SET board_initial_evidence=%s,
                board_detailed_evidence=%s,user_notification_evidence=%s,status=%s,updated_at=%s WHERE id=%s RETURNING id''',
                (req.board_initial_evidence,req.board_detailed_evidence,req.user_notification_evidence,req.status,int(time.time()),incident_id))
            if not cur.fetchone():raise HTTPException(404,'Incident not found')
            audit(cur,int(admin['sub']),'incident_evidence_updated',incident_id);conn.commit();return {'status':req.status}
        except Exception:conn.rollback();raise
        finally:conn.close()
    return router
