'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/lib/useAuth';
import { ClientDashboard } from './ClientDashboard';
import { TherapistDashboard } from './TherapistDashboard';

export default function DashboardPage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.push('/auth/login');
    }
  }, [loading, user, router]);

  if (loading || !user) {
    return (
      <div className="min-h-[50vh] flex items-center justify-center text-gray-500">
        Loading dashboard...
      </div>
    );
  }

  const isTherapist = user.type === 'therapist' || user.type === 'coach';
  const isIndividual = user.type === 'individual';

  if (isTherapist) {
    return <TherapistDashboard user={user} />;
  }

  if (isIndividual) {
    return <ClientDashboard user={user} />;
  }

  return (
    <div className="min-h-[50vh] flex items-center justify-center">
      <div className="text-center space-y-2">
        <h1 className="text-2xl font-semibold">Unsupported account type</h1>
        <p className="text-gray-500">
          Dashboard experience for <strong>{user.type}</strong> accounts is not available yet.
        </p>
      </div>
    </div>
  );
}
