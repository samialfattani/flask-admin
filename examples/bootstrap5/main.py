import datetime
import enum
import os

import sqlalchemy.orm as sqorm
import sqlalchemy_utils as sau
from flask import Flask
from flask import redirect
from flask import request
from flask import url_for
from flask_admin import Admin
from flask_admin.base import AdminIndexView
from flask_admin.base import expose
from flask_admin.contrib.fileadmin import FileAdmin
from flask_admin.contrib.sqla import ModelView
from flask_admin.form import rules
from flask_admin.form.fields import Select2Field
from flask_admin.form.upload import FileUploadField
from flask_admin.menu import MenuDivider
from flask_admin.menu import MenuLink
from flask_admin.theme import Bootstrap5Theme
from flask_babel import Babel
from flask_sqlalchemy import SQLAlchemy
from wtforms.fields import DateTimeLocalField
from wtforms.validators import DataRequired
from wtforms.validators import Email

from examples.bootstrap5.data import all_themes
from examples.bootstrap5.data import build_sample_db

# Create application
app = Flask(__name__)

# Create dummy secrey key so we can use sessions
app.config["SECRET_KEY"] = "123456790"

# Create in-memory database
app.config["DATABASE_FILE"] = "sample_db.sqlite"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + app.config["DATABASE_FILE"]
app.config["SQLALCHEMY_ECHO"] = True

db = SQLAlchemy(app)


def get_locale():
    return "en"


# Initialize babel
babel = Babel(app, locale_selector=get_locale)


class Social(enum.Enum):
    Unknown = "❌ Unknown"
    Single = "🔗 Single"
    Married = "💍 Married"
    Complicated = "❓ Complicated"

    @classmethod
    def _missing_(cls, value):
        """Hook called when a value is not found in the enumeration."""
        return cls.Unknown

    def __str__(self):
        return self.value

    def __repr__(self):
        return f"<Social.{self.name}: {self.value}>"


# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fname = db.Column(db.Unicode(64))
    email = db.Column(db.Unicode(64))
    active = db.Column(db.Boolean, default=True)
    dob = db.Column(db.Date)
    daily_reminder = db.Column(db.Time)
    created_at = db.Column(db.DateTime, default=datetime.datetime.now)
    social = db.Column(db.Enum(Social), default=Social.Single)
    # social2 = db.Column(sau.ChoiceType([(s, s) for s in Social]), nullable=True)
    social3 = db.Column(
        sau.ChoiceType(Social, impl=db.String()), nullable=True, default="Single"
    )
    social4: sqorm.Mapped[Social] = sqorm.mapped_column(
        db.Enum(Social, name="social4"), nullable=True, default=Social.Single
    )

    organization_id = db.Column(
        db.Integer, db.ForeignKey("organization.id"), nullable=False
    )
    organization = db.relationship("Organization", back_populates="users")
    attachment = db.Column(db.String(256), nullable=True)

    def __unicode__(self):
        return self.fname

    def __repr__(self):
        return self.name


class Organization(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(64))
    shortname = db.Column(db.Unicode(16))

    users = db.relationship("User", back_populates="organization")

    def __unicode__(self):
        return f"{self.name} {self.shortname}"

    def __repr__(self):
        return self.shortname


class Page(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Unicode(64))
    content = db.Column(db.UnicodeText)

    def __unicode__(self):
        return self.name


class Parent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))


class Fruit(enum.Enum):
    Apple = 1
    Banana = 2
    Orange = 3


class Child(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50))
    parent_id = db.Column(db.ForeignKey(Parent.id))

    # to test Select2 with modal
    fruit = db.Column(db.Enum(Fruit), nullable=True)

    parent = db.relationship(Parent, backref="children")


# Customized admin interface
class CustomView(ModelView):
    pass


class UserAdmin(CustomView):
    column_searchable_list = ("fname",)
    column_filters = (
        "fname",
        "email",
        "organization",
        "dob",
        "daily_reminder",
        "social",
        "social3",
        "social4",
        "active",
        "created_at",
    )
    column_labels = {
        "social3": "Social Status",
    }

    column_descriptions = {
        "social3": "The social status of the user",
        "daily_reminder": "This is a Description of daily reminder",
        # "attachment": "The attachment of the user"
    }

    column_choices = {
        "social3": [(s.name, s.value) for s in Social],
    }
    can_export = True
    export_types = ["csv", "xlsx"]

    column_editable_list = [
        "fname",
        "email",
        "active",
        "dob",
        "daily_reminder",
        "social",
        "social3",
        "social4",
        "organization",
        "created_at",
    ]

    form_overrides = {
        "organization_id": Select2Field,
        "created_at": DateTimeLocalField,
    }

    form_extra_fields = {
        "attachment": FileUploadField(
            "Attachment", description="The attachment of the user dwdwd"
        )
    }

    form_args = {
        "organization_id": {
            "choices": [(1, "x")],
            "coerce": int,
            "label": "Organization",
            "description": "select an organization for this user",
        },
        "email": {"validators": [DataRequired(), Email()]},
    }

    form_widget_args = {"fname": {"placeholder": "Enter your name"}}

    can_view_details = True
    can_set_page_size = True
    page_size = 3
    page_size_options = (3, 10, 20, 50, 100)

    form_create_rules = [
        rules.FieldSet(
            (
                rules.Row(
                    "fname", rules.Group("email", prepend="+", append="@example.com")
                ),
                "active",
                "dob",
                rules.Group(
                    "daily_reminder",
                    prepend={
                        "type": "html",
                        "html": """<span class="input-group-text">
                                      <i class="fa fa-clock"></i>
                                </span>""",
                    },
                ),
            ),
            header="Personal",
        ),
        rules.Group(
            "fname",
            append=(
                {"type": "field", "name": "social"},
                {"type": "field", "name": "social3"},
                {"type": "field", "name": "social4"},
                #   {'type': 'field', 'name': 'fname'},
                #   {'type': 'field', 'name': 'email'},
                {"type": "text", "text": "#"},
            ),
        ),
        # 'social',
        # 'social3',
        # 'social4',
        "attachment",
        rules.Header("Organization"),
        # rules.Field("organization_id"),
    ]
    form_edit_rules = form_create_rules

    def _organization_id_choices(self):
        return [(o.id, f"{o.name} ({o.shortname})") for o in Organization.query.all()]

    def make_form(self, create_or_edit_form, obj=None):
        form = create_or_edit_form(obj)
        # form.organization_id.choices = self._organization_id_choices()
        return form

    def create_form(self, obj=None):
        return self.make_form(super().create_form, obj)

    def edit_form(self, obj=None):
        return self.make_form(super().edit_form, obj)


class UserAdminModal(UserAdmin):
    create_modal = True
    edit_modal = True
    details_modal = True


class OrganizationAdmin(CustomView):
    column_searchable_list = ("name", "shortname")
    column_filters = ("name", "shortname")
    create_modal = True

    inline_models = [
        User,
    ]

    can_view_details = True


class ParentView(ModelView):
    inline_models = [Child]
    can_view_details = True


class ParentWithModal(ModelView):
    can_view_details = True

    create_modal = True
    edit_modal = True
    details_modal = True

    inline_models = [Child]


class MyAdminIndexView(AdminIndexView):
    def set_theme(self):
        reqTheme = request.args.get("theme")
        cookTheme = request.cookies.get("theme")

        t = reqTheme or cookTheme or "cosmo"

        if self.admin and self.admin.theme:
            if hasattr(self.admin.theme, "swatch"):
                self.admin.theme.swatch = t

    @expose("/change-theme")
    def change_theme(self):
        self.set_theme()

        next = request.referrer

        return redirect(next or url_for("admin.index"))


class FileAdminModal(FileAdmin):
    rename_modal = True
    edit_modal = True
    mkdir_modal = True
    upload_modal = True


# Flask views
@app.route("/")
def index_page():
    return '<a href="/admin/">Click me to get to Admin!</a>'


# Create admin with custom base template
admin = Admin(
    app,
    "Bootstrap5",
    theme=Bootstrap5Theme(swatch="default", fluid=True),
    index_view=MyAdminIndexView(
        menu_icon_type="fas",
        menu_icon_value="fa-home",
        menu_class_name="text-warning",
    ),
    category_icon_classes={
        "Menu": "fa fa-cog text-danger",
    },
)

# Add views
admin.add_view(
    UserAdmin(
        User,
        db.session,
        category="Menu",
        menu_icon_type="fas",
        menu_icon_value="fa-users",
        menu_class_name="text-warning",
    )
)
admin.add_view(
    UserAdminModal(
        User,
        db.session,
        category="Menu",
        endpoint="users_modals",
        name="Users with Modals",
    )
)
admin.add_view(OrganizationAdmin(Organization, db.session, category="Menu"))

admin.add_sub_category(name="Submenu", parent_name="Menu")
admin.add_view(CustomView(Page, db.session, category="Submenu"))
admin.add_view(FileAdmin("files/", name="Local Files", category="Menu"))
admin.add_view(
    FileAdminModal("files/", name="Local Files with Modals", category="Menu")
)

admin.add_view(ParentView(Parent, db.session, category="Menu"))
admin.add_view(
    ParentWithModal(
        Parent,
        db.session,
        category="Menu",
        endpoint="parent_with_modal",
        name="Parent with Modal",
    )
)


admin.add_link(
    MenuLink(
        name="link1",
        url="http://www.example.com/",
        class_name="text-warning bg-danger",
        icon_type="fas",
        icon_value="fa-external-link-alt",
    )
)

admin.add_link(
    MenuLink(
        name="link1",
        url="/",
        category="Links",
        icon_type="fa",
        icon_value="fa-users",
    )
)
admin.add_link(
    MenuLink(
        name="link2", url="/", category="Links", icon_type="fas", icon_value="fa-users"
    )
)
admin.add_menu_item(MenuDivider(), target_category="Links")
admin.add_link(
    MenuLink(
        name="link3",
        url="/",
        category="Links",
        icon_type="image",
        icon_value="man.png",
    )
)
admin.add_link(
    MenuLink(
        name="link4",
        url="/",
        category="Links",
        icon_type="image-url",
        icon_value="https://cdn-icons-png.freepik.com/256/1296/1296698.png?semt=ais_white_label",
    )
)


for t in all_themes:
    admin.add_link(
        MenuLink(
            name=f"{t.title()}",
            url=f"/admin/change-theme?theme={t}",
            category="Themes",
        )
    )


if __name__ == "__main__":
    # Build a sample db on the fly, if one does not exist yet.
    app_dir = os.path.realpath(os.path.dirname(__file__))
    database_path = os.path.join(app_dir, app.config["DATABASE_FILE"])
    if not os.path.exists(database_path):
        with app.app_context():
            build_sample_db(db, User, Page, Organization, Social, Parent, Child)

    # Start app
    app.run(debug=True)
