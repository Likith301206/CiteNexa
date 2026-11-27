const form = document.getElementById("citationForm");
const resultBox = document.getElementById("resultBox");
const citationResult = document.getElementById("citationResult");
const copyBtn = document.getElementById("copyBtn");
const saveBtn = document.getElementById("saveBtn");
const saveMessage = document.getElementById("saveMessage");

// =====================================
// DOI LOOKUP
// =====================================

const lookupDoiBtn = document.getElementById("lookupDoiBtn");
const doiMessage = document.getElementById("doiMessage");

lookupDoiBtn.addEventListener("click", async function () {

    const doi = document.getElementById("doi").value.trim();

    if (!doi) {
        doiMessage.textContent = "Please enter a DOI first.";
        doiMessage.style.color = "red";
        return;
    }

    lookupDoiBtn.disabled = true;
    lookupDoiBtn.textContent = "Searching...";
    doiMessage.textContent = "";

    try {

        const response = await fetch("/api/doi-lookup", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ doi: doi })
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || "DOI lookup failed.");
        }

        // Automatically fill available publication details

        document.getElementById("author").value =
            result.author || "";

        document.getElementById("title").value =
            result.title || "";

        document.getElementById("publisher").value =
            result.publisher || "";

        document.getElementById("year").value =
            result.year || "";

        document.getElementById("doi").value =
            result.doi || doi;

        document.getElementById("journal").value =
            result.journal || "";

        document.getElementById("volume").value =
            result.volume || "";

        document.getElementById("issue").value =
            result.issue || "";

        document.getElementById("pages").value =
            result.pages || "";

        document.getElementById("url").value =
            result.url || "";

        doiMessage.textContent =
            "Publication details retrieved successfully!";

        doiMessage.style.color = "green";

    } catch (error) {

        doiMessage.textContent = error.message;
        doiMessage.style.color = "red";

    } finally {

        lookupDoiBtn.disabled = false;
        lookupDoiBtn.textContent = "Lookup DOI";
    }
});


// =====================================
// FORM SUBMISSION
// =====================================

form.addEventListener("submit", function (event) {

    event.preventDefault();

    const sourceType = document.getElementById("sourceType").value;
    const style = document.getElementById("citationStyle").value;

    const author = document.getElementById("author").value.trim();
    const title = document.getElementById("title").value.trim();

    const publisher = document.getElementById("publisher").value.trim();
    const journal = document.getElementById("journal").value.trim();

    const year = document.getElementById("year").value.trim();

    const volume = document.getElementById("volume").value.trim();
    const issue = document.getElementById("issue").value.trim();
    const pages = document.getElementById("pages").value.trim();

    const publicationDate =
        document.getElementById("publicationDate").value;

    const accessDate =
        document.getElementById("accessDate").value;

    const url = document.getElementById("url").value.trim();
    const doi = document.getElementById("doi").value.trim();
    const edition = document.getElementById("edition").value.trim();

    const authors = parseAuthors(author);

    // Required field validation

    if (!sourceType || !style || !author || !title) {
        alert("Please fill in all required fields.");
        return;
    }

    if (authors.length === 0) {
        alert("Please enter at least one valid author name.");
        return;
    }

    if (authors.some(name => name.split(/\s+/).length < 2)) {
        alert("Please enter both first name and surname for each author.");
        return;
    }

    if (
        (sourceType === "journal" || sourceType === "conference") &&
        !journal
    ) {
        alert("Please enter the journal or conference name.");
        return;
    }

    if (sourceType === "book" && !publisher) {
        alert("Please enter the publisher name.");
        return;
    }

    // DOI validation

    if (doi) {

        const cleanedDOI = doi.replace(
            /^https?:\/\/(dx\.)?doi\.org\//i,
            ""
        );

        const doiPattern = /^10\.\d{4,9}\/\S+$/;

        if (!doiPattern.test(cleanedDOI)) {
            alert("Please enter a valid DOI.");
            return;
        }
    }

    // URL validation

    if (url) {

        try {

            const parsedURL = new URL(url);

            if (!["http:", "https:"].includes(parsedURL.protocol)) {
                throw new Error("Invalid URL");
            }

        } catch (error) {

            alert("Please enter a valid website URL starting with http:// or https://.");
            return;
        }
    }

    if (sourceType === "website" && !url && !doi) {
        alert("Please enter a website URL or DOI.");
        return;
    }

    // Publication year validation

    if (year && (!/^\d{4}$/.test(year) || Number(year) < 1000)) {
        alert("Please enter a valid four-digit publication year.");
        return;
    }

    // All citation information

    const citationData = {
        sourceType,
        style,
        author,
        title,
        publisher,
        journal,
        year,
        volume,
        issue,
        pages,
        publicationDate,
        accessDate,
        url,
        doi,
        edition
    };

    let citation = "";

    if (style === "IEEE") {
        citation = generateIEEE(citationData);
    } else if (style === "APA") {
        citation = generateAPA(citationData);
    } else if (style === "MLA") {
        citation = generateMLA(citationData);
    }

    citationResult.textContent = citation;

    resultBox.style.display = "block";

    saveMessage.textContent = "";

});


// =====================================
// COMMON HELPER FUNCTIONS
// =====================================

function parseAuthors(author) {

    return author
        .split(";")
        .map(name => name.trim())
        .filter(Boolean);

}


// IEEE AUTHOR FORMATTING

function formatIEEEAuthors(author) {

    return parseAuthors(author).map(name => {

        const parts = name.split(/\s+/);
        const surname = parts.pop();

        const initials = parts.map(
            part => part[0].toUpperCase() + "."
        );

        return [...initials, surname].join(" ");

    }).join(", ");

}


// APA AUTHOR FORMATTING

function formatAPAAuthors(author) {

    const authors = parseAuthors(author).map(name => {

        const parts = name.split(/\s+/);
        const surname = parts.pop();

        const initials = parts.map(
            part => part[0].toUpperCase() + "."
        );

        return `${surname}, ${initials.join(" ")}`.trim();

    });

    if (authors.length === 1) {
        return authors[0];
    }

    if (authors.length === 2) {
        return `${authors[0]}, & ${authors[1]}`;
    }

    if (authors.length <= 20) {

        return authors.slice(0, -1).join(", ") +
            ", & " + authors[authors.length - 1];
    }

    return authors.slice(0, 19).join(", ") +
        ", ... " + authors[authors.length - 1];

}


// MLA AUTHOR FORMATTING

function formatMLAAuthors(author) {

    const authors = parseAuthors(author);

    if (authors.length === 1) {

        const parts = authors[0].split(/\s+/);
        const surname = parts.pop();

        return `${surname}, ${parts.join(" ")}`;
    }

    if (authors.length === 2) {

        const firstParts = authors[0].split(/\s+/);
        const surname = firstParts.pop();

        return `${surname}, ${firstParts.join(" ")}, and ${authors[1]}`;
    }

    return `${authors[0]}, et al.`;

}


// DOI FORMATTING

function formatDOI(doi) {

    if (!doi) return "";

    const cleaned = doi.replace(
        /^https?:\/\/(dx\.)?doi\.org\//i,
        ""
    );

    return `https://doi.org/${cleaned}`;

}


// PUBLICATION YEAR

function getYear(year) {

    return year || "n.d.";

}


// =====================================
// IEEE CITATION GENERATOR
// =====================================

function generateIEEE(data) {

    const {
        sourceType, author, title, publisher, journal,
        year, volume, issue, pages,
        publicationDate, accessDate, url, doi, edition
    } = data;

    const authors = formatIEEEAuthors(author);
    const date = getYear(year);

    const doiText = doi ? `, doi: ${doi}` : "";

    if (sourceType === "book") {

        return `${authors}, ${title}${edition ? `, ${edition} ed.` : ""}. ${publisher}, ${date}.`;
    }

    if (sourceType === "journal") {

        return `${authors}, "${title}," ${journal}, ${volume ? `vol. ${volume}, ` : ""}${issue ? `no. ${issue}, ` : ""}${pages ? `pp. ${pages}, ` : ""}${date}${doiText}.`;
    }

    if (sourceType === "website") {

        const identifier = url || formatDOI(doi);

        return `${authors}, "${title}," ${publisher}, ${publicationDate || date}. [Online]. Available: ${identifier}${accessDate ? ` [Accessed: ${accessDate}]` : ""}.`;
    }

    if (sourceType === "conference") {

        return `${authors}, "${title}," in ${journal}, ${date}${pages ? `, pp. ${pages}` : ""}${doiText}.`;
    }

    return `${authors}, "${title}," ${publisher}, ${date}.`;

}


// =====================================
// APA 7 CITATION GENERATOR
// =====================================

function generateAPA(data) {

    const {
        sourceType, author, title, publisher, journal,
        year, volume, issue, pages,
        publicationDate, accessDate, url, doi, edition
    } = data;

    const authors = formatAPAAuthors(author);
    const date = getYear(year);

    const doiURL = formatDOI(doi);

    if (sourceType === "book") {

        return `${authors} (${date}). ${title}${edition ? ` (${edition} ed.)` : ""}. ${publisher}.`;
    }

    if (sourceType === "journal") {

        return `${authors} (${date}). ${title}. ${journal}, ${volume || ""}${issue ? `(${issue})` : ""}${pages ? `, ${pages}` : ""}.${doiURL ? ` ${doiURL}` : ""}`;
    }

    if (sourceType === "website") {

        const dateValue = publicationDate || date;
        const identifier = url || doiURL;

        return `${authors} (${dateValue}). ${title}. ${publisher}.${identifier ? ` ${identifier}` : ""}`;
    }

    if (sourceType === "conference") {

        return `${authors} (${date}). ${title}. In ${journal}${pages ? ` (pp. ${pages})` : ""}.${doiURL ? ` ${doiURL}` : ""}`;
    }

    return `${authors} (${date}). ${title}. ${publisher}.`;

}


// =====================================
// MLA 9 CITATION GENERATOR
// =====================================

function generateMLA(data) {

    const {
        sourceType, author, title, publisher, journal,
        year, volume, issue, pages,
        publicationDate, accessDate, url, doi, edition
    } = data;

    const authors = formatMLAAuthors(author);
    const date = publicationDate || getYear(year);

    const identifier = doi
        ? formatDOI(doi)
        : url;

    if (sourceType === "book") {

        return `${authors}. ${title}. ${edition ? `${edition} ed., ` : ""}${publisher}, ${date}.`;
    }

    if (sourceType === "journal") {

        return `${authors}. "${title}." ${journal}, vol. ${volume || "N/A"}, no. ${issue || "N/A"}, ${date}, pp. ${pages || "N/A"}.${identifier ? ` ${identifier}.` : ""}`;
    }

    if (sourceType === "website") {

        return `${authors}. "${title}." ${publisher}, ${date}.${url ? ` ${url}.` : ""}${accessDate ? ` Accessed ${accessDate}.` : ""}`;
    }

    if (sourceType === "conference") {

        return `${authors}. "${title}." ${journal}, ${date}${pages ? `, pp. ${pages}` : ""}.${identifier ? ` ${identifier}.` : ""}`;
    }

    return `${authors}. "${title}." ${publisher}, ${date}.`;

}


// =====================================
// COPY CITATION
// =====================================

copyBtn.addEventListener("click", async function () {

    try {

        await navigator.clipboard.writeText(
            citationResult.textContent
        );

        copyBtn.textContent = "Copied!";

        setTimeout(() => {
            copyBtn.textContent = "Copy Citation";
        }, 1500);

    } catch (error) {

        alert("Unable to copy. Please copy manually.");
    }

});


// =====================================
// SAVE REFERENCE
// =====================================

saveBtn.addEventListener("click", async function () {

    const referenceData = {

        source_type: document.getElementById("sourceType").value,

        citation_style: document.getElementById("citationStyle").value,

        author: document.getElementById("author").value.trim(),

        title: document.getElementById("title").value.trim(),

        citation: citationResult.textContent,

        // Publication metadata

        publication_year: document.getElementById("year").value.trim(),

        publisher: document.getElementById("publisher").value.trim(),

        journal: document.getElementById("journal").value.trim(),

        volume: document.getElementById("volume").value.trim(),

        issue: document.getElementById("issue").value.trim(),

        pages: document.getElementById("pages").value.trim(),

        doi: document.getElementById("doi").value.trim(),

        url: document.getElementById("url").value.trim()

    };

    saveBtn.disabled = true;
    saveBtn.textContent = "Saving...";

    try {

        const response = await fetch("/api/references", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(referenceData)

        });

        const result = await response.json();

        if (response.ok) {

            saveMessage.textContent =
                "Reference saved successfully!";

            saveMessage.style.color = "green";

        } else if (response.status === 409) {

            saveMessage.textContent =
                "This reference already exists!";

            saveMessage.style.color = "red";

        } else {

            saveMessage.textContent =
                result.message || "Unable to save reference.";

            saveMessage.style.color = "red";
        }

    } catch (error) {

        saveMessage.textContent =
            "Something went wrong while saving.";

        saveMessage.style.color = "red";

    } finally {

        saveBtn.disabled = false;
        saveBtn.textContent = "Save Reference";

    }

});