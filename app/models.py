import datetime
from typing import List
from xmlrpc.client import SERVER_ERROR
from sqlalchemy import  Column, DateTime, ForeignKey, Integer, String, Table, text
from .database import Base
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import relationship


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email : Mapped[str] = mapped_column(nullable=False, unique= True)
    password: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True),nullable=False, server_default=text('now()'))
    phone_number : Mapped[str] = mapped_column(nullable=True)
    posts: Mapped[List["Post"]] = relationship( back_populates='user')

    # def __repr__(self) -> int:
    #    return f"<User id={self.id}>"


class Post(Base):
    __tablename__ = 'posts'

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(30), nullable=False)
    content: Mapped[str] = mapped_column(nullable=False)
    published: Mapped[bool] = mapped_column(server_default='TRUE', nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True),nullable=False, server_default=text('now()'))
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE',onupdate='CASCADE'), nullable=False)
    user: Mapped["User"] = relationship(back_populates='posts')

    #def __repr__(self) -> int:
    #    return f"<Post id={self.id} by {self.user.id}>"

class Vote(Base):
    __tablename__ = 'votes'
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id",ondelete="CASCADE"),primary_key=True)






