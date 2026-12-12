from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.db.models import SkillDictionary, User
from app.db.session import get_db
from app.schemas.resume import SkillDictionaryCreate, SkillDictionaryOut, SkillDictionaryUpdate

router = APIRouter(prefix="/skills", tags=["Skill Dictionary"])


@router.get("", response_model=list[SkillDictionaryOut])
def list_skills(
    category: str | None = None,
    search: str | None = None,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(SkillDictionary)
    if category:
        q = q.filter(SkillDictionary.category == category)
    rows = q.order_by(SkillDictionary.category.asc(), SkillDictionary.canonical_name.asc()).all()
    if search:
        s = search.strip().lower()
        rows = [
            r
            for r in rows
            if s in r.canonical_name.lower()
            or any(s in syn.lower() for syn in (r.synonyms_json or []))
        ]
    return rows


@router.post("", response_model=SkillDictionaryOut, status_code=status.HTTP_201_CREATED)
def create_skill(
    payload: SkillDictionaryCreate,
    _: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(SkillDictionary)
        .filter(SkillDictionary.canonical_name == payload.canonical_name.strip())
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Skill with this canonical name already exists.",
        )
    skill = SkillDictionary(
        canonical_name=payload.canonical_name.strip(),
        category=payload.category.strip(),
        synonyms_json=[s.strip().lower() for s in payload.synonyms if s.strip()],
        description=payload.description,
        is_active=True,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


@router.patch("/{skill_id}", response_model=SkillDictionaryOut)
def update_skill(
    skill_id: int,
    payload: SkillDictionaryUpdate,
    _: User = Depends(require_roles("recruiter", "admin")),
    db: Session = Depends(get_db),
):
    skill = db.query(SkillDictionary).filter(SkillDictionary.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    data = payload.model_dump(exclude_unset=True)
    if "synonyms" in data:
        skill.synonyms_json = [s.strip().lower() for s in (data.pop("synonyms") or []) if s.strip()]
    for k, v in data.items():
        setattr(skill, k, v)
    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/{skill_id}")
def delete_skill(
    skill_id: int,
    _: User = Depends(require_roles("admin", "recruiter")),
    db: Session = Depends(get_db),
):
    skill = db.query(SkillDictionary).filter(SkillDictionary.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found")
    db.delete(skill)
    db.commit()
    return {"message": "Skill removed from dictionary"}
