import { useEffect, useState } from 'react';
import { useAuthStore } from '@/features/auth/store/authStore';
import api from '@/shared/api';

type UserItem = {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  role: 'USER' | 'ADMIN';
  status: 'ACTIVE' | 'INACTIVE';
  language: 'ar' | 'en';
  created_at: string;
};

type EditUserPayload = Partial<Pick<UserItem, 'first_name' | 'last_name' | 'language'>> & {
  role?: UserItem['role'];
  status?: UserItem['status'];
};

function Modal({ open, onClose, children, title }: { open: boolean; onClose: () => void; children: React.ReactNode; title: string; }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[1000] flex items-center justify-center bg-black/30 p-4">
      <div className="w-full max-w-lg bg-white dark:bg-gray-800 rounded-2xl border border-gray-200 dark:border-gray-700 shadow-2xl overflow-hidden" dir="rtl">
        <div className="px-5 py-3 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
          <h3 className="text-lg font-bold text-gray-900 dark:text-white">{title}</h3>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-800 dark:text-gray-400 dark:hover:text-gray-200">✕</button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

export default function UsersAdminPage() {
  const { user, isAuthenticated, isLoading } = useAuthStore();
  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);
  const [editing, setEditing] = useState<UserItem | null>(null);
  const [createForm, setCreateForm] = useState({ email: '', password: '', first_name: '', last_name: '', language: 'ar' as 'ar' | 'en', role: 'USER' as 'USER' | 'ADMIN' });
  const [deleting, setDeleting] = useState<UserItem | null>(null);

  const isAdmin = (user?.role && (user.role as string).toUpperCase() === 'ADMIN') || false;

  const loadUsers = async () => {
    setLoading(true);
    try {
      const res = await api.get('/auth/admin/users');
      setUsers(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!isLoading && isAdmin) loadUsers();
  }, [isLoading, isAdmin]);

  const submitCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post('/auth/admin/users', createForm);
      setCreateForm({ email: '', password: '', first_name: '', last_name: '', language: 'ar', role: 'USER' });
      setCreateOpen(false);
      await loadUsers();
    } finally {
      setLoading(false);
    }
  };

  const openEdit = (u: UserItem) => {
    setEditing(u);
    setEditOpen(true);
  };

  const submitEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    setLoading(true);
    try {
      const payload: EditUserPayload = {
        first_name: editing.first_name,
        last_name: editing.last_name,
        language: editing.language,
        role: editing.role,
        status: editing.status,
      };
      await api.put(`/auth/admin/users/${editing.id}`, payload);
      setEditOpen(false);
      await loadUsers();
    } finally {
      setLoading(false);
    }
  };

  const openDelete = (u: UserItem) => {
    setDeleting(u);
    setDeleteOpen(true);
  };

  const submitDelete = async () => {
    if (!deleting) return;
    setLoading(true);
    try {
      await api.delete(`/auth/admin/users/${deleting.id}`);
      setDeleteOpen(false);
      setDeleting(null);
      await loadUsers();
    } finally {
      setLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="p-8" dir="rtl">
        <div className="flex items-center justify-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
        </div>
      </div>
    );
  }

  if (!isAuthenticated || !isAdmin) {
    return (
      <div className="p-4">
        <div className="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-700 text-yellow-800 dark:text-yellow-200 rounded-xl p-4">
          ليس لديك صلاحية للوصول إلى هذه الصفحة.
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6" dir="rtl">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-gray-900 dark:text-white">إدارة المستخدمين</h1>
        <div className="flex items-center gap-2">
          <button onClick={() => setCreateOpen(true)} className="px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-700 text-white">مستخدم جديد</button>
          {user && (
            <button
              onClick={() => {
                // Open edit modal for current user
                const me = users.find(u => u.id === user.id) || {
                  id: user.id,
                  email: user.email,
                  first_name: user.first_name,
                  last_name: user.last_name,
                  role: (user as any).role,
                  status: 'ACTIVE' as UserItem['status'],
                  language: (user.language as 'ar' | 'en') || 'ar',
                  created_at: new Date().toISOString(),
                } as UserItem;
                openEdit(me);
              }}
              className="px-4 py-2 rounded-lg border hover:bg-gray-50 dark:hover:bg-gray-700"
            >
              تعديل ملفي
            </button>
          )}
        </div>
      </div>


      {/* Users table */}
      <div className="bg-white dark:bg-gray-800 rounded-xl border border-gray-200 dark:border-gray-700 overflow-hidden">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50 dark:bg-gray-700/50 text-gray-700 dark:text-gray-200">
            <tr>
              <th className="text-right p-3">البريد</th>
              <th className="text-right p-3">الاسم</th>
              <th className="text-right p-3">الدور</th>
              <th className="text-right p-3">الحالة</th>
              <th className="text-right p-3">الإعدادات</th>
            </tr>
          </thead>
          <tbody>
            {users.map(u => (
              <tr key={u.id} className="border-t border-gray-100 dark:border-gray-700">
                <td className="p-3 align-middle">{u.email}</td>
                <td className="p-3 align-middle">{u.first_name} {u.last_name}</td>
                <td className="p-3">
                  <span className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 dark:bg-gray-700">
                    {u.role === 'ADMIN' ? 'مدير' : 'مستخدم'}
                  </span>
                </td>
                <td className="p-3">
                  <span className={`inline-flex items-center px-2 py-1 rounded text-xs ${u.status === 'ACTIVE' ? 'bg-green-100 text-green-700 dark:bg-green-900/20 dark:text-green-300' : 'bg-red-100 text-red-700 dark:bg-red-900/20 dark:text-red-300'}`}>
                    {u.status === 'ACTIVE' ? 'نشط' : 'غير نشط'}
                  </span>
                </td>
                <td className="p-3 w-32">
                  <div className="flex items-center gap-1">
                    <button onClick={() => openEdit(u)} className="px-2 py-1 text-xs rounded border hover:bg-gray-50 dark:hover:bg-gray-700">تعديل</button>
                    <button onClick={() => openDelete(u)} className="px-2 py-1 text-xs rounded border border-red-300 text-red-600 hover:bg-red-50 dark:hover:bg-red-900/20">حذف</button>
                  </div>
                </td>
              </tr>
            ))}
            {users.length === 0 && !loading && (
              <tr>
                <td className="p-4 text-center text-gray-500" colSpan={5}>لا يوجد مستخدمون</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Create Modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="مستخدم جديد">
        <form onSubmit={submitCreate} className="grid grid-cols-1 gap-3">
          <input className="input" placeholder="البريد الإلكتروني" value={createForm.email} onChange={e => setCreateForm({ ...createForm, email: e.target.value })} required />
          <input className="input" placeholder="كلمة المرور" type="password" value={createForm.password} onChange={e => setCreateForm({ ...createForm, password: e.target.value })} required />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <input className="input" placeholder="الاسم الأول" value={createForm.first_name} onChange={e => setCreateForm({ ...createForm, first_name: e.target.value })} required />
            <input className="input" placeholder="اسم العائلة" value={createForm.last_name} onChange={e => setCreateForm({ ...createForm, last_name: e.target.value })} required />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <select className="input" value={createForm.language} onChange={e => setCreateForm({ ...createForm, language: e.target.value as 'ar' | 'en' })}>
              <option value="ar">العربية</option>
              <option value="en">English</option>
            </select>
            <select className="input" value={createForm.role} onChange={e => setCreateForm({ ...createForm, role: e.target.value as 'USER' | 'ADMIN' })}>
              <option value="USER">مستخدم</option>
              <option value="ADMIN">مدير</option>
            </select>
          </div>
          <div className="flex items-center justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="px-4 py-2 rounded-lg border">إلغاء</button>
            <button disabled={loading} className="px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-700 text-white">حفظ</button>
          </div>
        </form>
      </Modal>

      {/* Edit Modal */}
      <Modal open={editOpen} onClose={() => setEditOpen(false)} title="تعديل المستخدم">
        {editing && (
          <form onSubmit={submitEdit} className="grid grid-cols-1 gap-3">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input className="input" placeholder="الاسم الأول" value={editing.first_name} onChange={e => setEditing({ ...editing, first_name: e.target.value })} />
              <input className="input" placeholder="اسم العائلة" value={editing.last_name} onChange={e => setEditing({ ...editing, last_name: e.target.value })} />
            </div>
            <select className="input" value={editing.language} onChange={e => setEditing({ ...editing, language: e.target.value as 'ar' | 'en' })}>
              <option value="ar">العربية</option>
              <option value="en">English</option>
            </select>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <select className="input" value={editing.role} onChange={e => setEditing({ ...editing, role: e.target.value as UserItem['role'] })}>
                <option value="USER">مستخدم</option>
                <option value="ADMIN">مدير</option>
              </select>
              <select className="input" value={editing.status} onChange={e => setEditing({ ...editing, status: e.target.value as UserItem['status'] })}>
                <option value="ACTIVE">نشط</option>
                <option value="INACTIVE">غير نشط</option>
              </select>
            </div>
            <div className="flex items-center justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditOpen(false)} className="px-4 py-2 rounded-lg border">إلغاء</button>
              <button disabled={loading} className="px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-700 text-white">حفظ</button>
            </div>
          </form>
        )}
      </Modal>

      {/* Delete Confirm Modal */}
      <Modal open={deleteOpen} onClose={() => setDeleteOpen(false)} title="تأكيد الحذف">
        <div className="space-y-4">
          <p className="text-sm text-gray-700 dark:text-gray-300">سيتم حذف المستخدم وجميع بياناته بشكل دائم. هل أنت متأكد؟</p>
          {deleting && (
            <div className="text-sm bg-gray-50 dark:bg-gray-700/40 border border-gray-200 dark:border-gray-600 rounded-lg p-3">
              <div><span className="text-gray-500">البريد:</span> {deleting.email}</div>
              <div><span className="text-gray-500">الاسم:</span> {deleting.first_name} {deleting.last_name}</div>
            </div>
          )}
          <div className="flex items-center justify-end gap-2">
            <button onClick={() => setDeleteOpen(false)} className="px-4 py-2 rounded-lg border">إلغاء</button>
            <button onClick={submitDelete} disabled={loading} className="px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white">حذف</button>
          </div>
        </div>
      </Modal>
    </div>
  );
}


