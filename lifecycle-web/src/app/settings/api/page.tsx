import { redirect } from 'next/navigation';

export default function ApiSettingsRedirect() {
    redirect('/settings?tab=api');
}
