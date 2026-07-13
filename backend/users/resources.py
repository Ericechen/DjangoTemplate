from import_export import resources, fields
from .models import CustomUser

class UserResource(resources.ModelResource):
    username = fields.Field(column_name='使用者名稱', attribute='username')
    email = fields.Field(column_name='帳號 (Email，登入憑證)', attribute='email')
    full_name = fields.Field(column_name='真實姓名', attribute='full_name')
    username = fields.Field(attribute='username', column_name='使用者名稱')
    email = fields.Field(attribute='email', column_name='電子信箱')
    full_name = fields.Field(attribute='full_name', column_name='真實姓名')
    job_title = fields.Field(attribute='job_title', column_name='職稱')
    phone = fields.Field(attribute='phone', column_name='聯繫方式')
    is_admin_staff = fields.Field(attribute='is_admin_staff', column_name='是否為管理員')
    is_first_login = fields.Field(attribute='is_first_login', column_name='是否為首次登入')

    class Meta:
        model = CustomUser
        import_id_fields = ('email',)  # Identify duplicate users using email
        fields = (
            'username', 'email', 'full_name', 
            'job_title', 'phone', 'is_admin_staff', 'is_first_login'
        )

    @classmethod
    def get_sample_data(cls):
        return [
            ['john_doe', 'john.doe@example.com', '張小明', '工程師', '0912345678', 'False', 'True'],
            ['admin_jane', 'jane.admin@example.com', '李美華', '主任', '0922333444', 'True', 'True']
        ]

    def before_import_row(self, row, **kwargs):
        # Generate username if not provided but email exists
        email_val = row.get('帳號 (Email，登入憑證)')
        username_val = row.get('使用者名稱')
        if not username_val and email_val:
            row['使用者名稱'] = email_val.split('@')[0]
        
        # Ensure default boolean fields are set correctly if not present
        if '是否為管理員' not in row:
            row['是否為管理員'] = False
        if '是否為首次登入' not in row:
            row['是否為首次登入'] = True

    def before_save_instance(self, instance, row, **kwargs):
        # Set default password for new users
        if not instance.id:
            instance.set_password('Changeme123!')
