from getpass import getpass

from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db import engine
from backend.app.models import MANAGER_ROLE_ID, User


def main() -> None:
    if engine is None:
        raise SystemExit("Подключение к PostgreSQL не настроено.")

    with Session(engine) as session:
        manager_id = session.scalar(
            select(User.id).where(User.role_id == MANAGER_ROLE_ID)
        )
        if manager_id is not None:
            raise SystemExit("Менеджер уже существует.")

        username = input("Логин менеджера [manager]: ").strip() or "manager"
        if len(username) > 128:
            raise SystemExit("Логин должен содержать не больше 128 символов.")

        password = getpass("Новый пароль: ")
        if not 5 <= len(password) <= 1024:
            raise SystemExit("Пароль должен содержать от 5 до 1024 символов.")
        if password != getpass("Повтори пароль: "):
            raise SystemExit("Пароли не совпадают.")

        session.add(
            User(
                username=username,
                password_hash=PasswordHash.recommended().hash(password),
                role_id=MANAGER_ROLE_ID,
            )
        )
        try:
            session.commit()
        except IntegrityError:
            raise SystemExit("Менеджер уже существует или логин занят.") from None

    print(f"Менеджер {username!r} создан.")


if __name__ == "__main__":
    main()