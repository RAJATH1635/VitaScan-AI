"use client";

import Link from "next/link";
import {
  Brain,
  ActivitySquare,
  Activity,
  Droplet,
  UploadCloud,
  FileText,
  Calendar,
  Stethoscope,
  ShieldCheck,
  ArrowLeft,
  CheckCircle2,
} from "lucide-react";

export default function HelpDocumentationPage() {
  const modules = [
    {
      title: "Dementia Screening",
      modality: "Brain MRI Image (.png, .jpg, .jpeg)",
      icon: Brain,
      color: "bg-purple-50 text-purple-600 border-purple-100",
      desc: "Screens axial/coronal Brain MRI scans for early cognitive impairment and hippocampal volume reduction patterns.",
    },
    {
      title: "Breast Cancer Screening",
      modality: "Ultrasound / Histopathology (.png, .jpg, .jpeg)",
      icon: ActivitySquare,
      color: "bg-pink-50 text-pink-600 border-pink-100",
      desc: "Evaluates breast ultrasound sonograms and histopathology slides to differentiate benign vs. malignant features.",
    },
    {
      title: "Malaria Screening",
      modality: "Blood Smear Microscopy (.png, .jpg, .jpeg)",
      icon: Activity,
      color: "bg-amber-50 text-amber-600 border-amber-100",
      desc: "Analyzes Giemsa-stained thin blood smear images for Plasmodium falciparum ring-form trophozoites.",
    },
    {
      title: "Anemia Screening",
      modality: "Complete Blood Count CSV (.csv)",
      icon: Droplet,
      color: "bg-rose-50 text-rose-600 border-rose-100",
      desc: "Processes structured CBC laboratory CSV parameters (Hemoglobin, MCV, MCH, RBC) to flag iron-deficiency anemia.",
    },
  ];

  return (
    <div className="max-w-5xl mx-auto p-4 md:p-8 pb-12 space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-blue-600 hover:text-blue-700 mb-3"
          >
            <ArrowLeft size={16} /> Back to Dashboard
          </Link>
          <h1 className="text-3xl font-extrabold text-gray-900 tracking-tight">
            Documentation Center
          </h1>
          <p className="text-gray-500 font-medium mt-1">
            Complete guide to VitaScan AI multi-disease screening modules and clinical workflows.
          </p>
        </div>
        <Link
          href="/dashboard/new-scan"
          className="inline-flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 rounded-xl text-sm font-semibold shadow-sm transition-colors self-start"
        >
          <UploadCloud size={16} /> Start New Scan
        </Link>
      </div>

      {/* Supported Diagnostic Modules */}
      <section className="space-y-4">
        <h2 className="text-xl font-bold text-gray-900">Supported Diagnostic Modules</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {modules.map((m) => (
            <div
              key={m.title}
              className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6 flex items-start gap-4"
            >
              <div className={`w-12 h-12 rounded-xl border flex items-center justify-center shrink-0 ${m.color}`}>
                <m.icon size={22} />
              </div>
              <div>
                <h3 className="font-bold text-gray-900">{m.title}</h3>
                <p className="text-xs font-semibold text-blue-600 mt-0.5 mb-2">{m.modality}</p>
                <p className="text-sm text-gray-600 leading-relaxed">{m.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Step-by-Step Workflow */}
      <section className="bg-white rounded-2xl border border-gray-100 shadow-sm p-6 md:p-8 space-y-5">
        <h2 className="text-xl font-bold text-gray-900">How VitaScan AI Works</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-3">
            <h3 className="font-bold text-cyan-700 flex items-center gap-2 text-sm uppercase tracking-wider">
              <FileText size={16} /> Patient Portal
            </h3>
            <ul className="space-y-2 text-sm text-gray-600">
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-cyan-600 shrink-0 mt-0.5" />
                <span>Register or sign in via the Patient Portal.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-cyan-600 shrink-0 mt-0.5" />
                <span>Upload an MRI, Ultrasound, Blood Smear image, or CBC CSV (or try preloaded sample scans).</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-cyan-600 shrink-0 mt-0.5" />
                <span>Inspect the AI report, confidence score, 3 specialist referrals, and download a PDF report.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-cyan-600 shrink-0 mt-0.5" />
                <span>Book consultations directly from your report or the Appointments page.</span>
              </li>
            </ul>
          </div>

          <div className="space-y-3">
            <h3 className="font-bold text-blue-700 flex items-center gap-2 text-sm uppercase tracking-wider">
              <Stethoscope size={16} /> Doctor Workspace
            </h3>
            <ul className="space-y-2 text-sm text-gray-600">
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-blue-600 shrink-0 mt-0.5" />
                <span>Review incoming patient appointments in real time from the Doctor Dashboard.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-blue-600 shrink-0 mt-0.5" />
                <span>Inspect pending patient AI scan reports, add clinical observations, and approve reports.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-blue-600 shrink-0 mt-0.5" />
                <span>Document structured consultation notes and issue patient prescriptions.</span>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 size={16} className="text-blue-600 shrink-0 mt-0.5" />
                <span>Maintain verified credentials and clinical profile details.</span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      {/* Clinical Notice */}
      <div className="bg-blue-50/70 border border-blue-100 rounded-2xl p-6 flex items-start gap-4">
        <ShieldCheck size={24} className="text-blue-600 shrink-0 mt-0.5" />
        <div>
          <h3 className="font-bold text-blue-900 text-sm uppercase tracking-wider mb-1">
            Clinical Decision Support Notice
          </h3>
          <p className="text-sm text-blue-800 leading-relaxed">
            VitaScan AI provides AI-assisted preliminary screening to support qualified healthcare
            professionals. It is not a substitute for formal medical diagnosis, pathology confirmation,
            or clinical judgment.
          </p>
        </div>
      </div>

      {/* Quick Navigation */}
      <div className="flex flex-wrap gap-3">
        <Link
          href="/dashboard/appointments"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-gray-200 text-sm font-semibold text-gray-700 hover:bg-gray-50 transition-colors"
        >
          <Calendar size={16} /> Appointments
        </Link>
        <Link
          href="/dashboard/reports"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-gray-200 text-sm font-semibold text-gray-700 hover:bg-gray-50 transition-colors"
        >
          <FileText size={16} /> View Reports
        </Link>
      </div>
    </div>
  );
}
